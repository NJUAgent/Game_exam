"""Thin CREATE adapter: Chain REAction Tool Environment (clvrai/create).

The adapter wraps the deterministic native CREATE Gym levels (Push, Cannon,
Seesaw and a frozen multi-stage Chain JSON level built on the CREATE JSON
format).  The agent sees the native rendered image plus the frozen curated
tool inventory, and submits one textual placement ``"<tool_index> <x> <y>"``.
The engine is pinned at the upstream commit; the initial state hash is
calibrated from a real run.
"""
import importlib.metadata
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

ENGINE_COMMIT = '8d180cbdca01f4561655b889e82325a387afbeb6'
LEVELS = {
    'push-easy': 'CreateLevelPush_Det-v0',
    'cannon-medium': 'CreateLevelCannon_Det-v0',
    'seesaw-hard': 'CreateLevelSeesaw_Det-v0',
    'chain-expert': 'CreateLevelChainExam_Det-v0',
}

CHAIN_JSON = {
    'name': 'ChainExam',
    'lvl_type': 'marker',
    'target': '[0.1, -0.25 + OFFSET]',
    'goal': '[-0.7, -0.75 + OFFSET]',
    'marker_sec_goals': ['[0.6, 0.3]'],
    'target_sec_goals': ['[-0.3, -0.45]'],
    'rnd': {},
    'env': [
        {'name': 'marker_ball', 'pos': [0.6, 0.75], 'id': 0},
        {'name': 'medium_floor', 'pos': '[0.1, -0.25]', 'id': 0, 'thickness': 1,
         'color': 'STEELBLUE'},
        {'name': 'medium_floor', 'pos': '[-0.7, -0.75]', 'id': 1, 'thickness': 1,
         'color': 'STEELBLUE'},
    ],
}

# Frozen curated tool profile.  Each tuple is matched against ToolGenerator's
# deterministic tool list; labels/params are exposed to the agent.
TOOL_SPECS = [
    ('Ramp', {'angle': 0.0, 'length': 14.0}),
    ('Ramp', {'angle': math.pi / 6, 'length': 14.0}),
    ('Ramp', {'angle': math.pi / 4, 'length': 14.0}),
    ('Ramp', {'angle': math.pi / 3, 'length': 14.0}),
    ('Trampoline', {'angle': math.pi / 6, 'length': 14.0}),
    ('Trampoline', {'angle': math.pi / 4, 'length': 14.0}),
    ('Trampoline', {'angle': math.pi / 3, 'length': 14.0}),
    ('See_Saw', {'length': 16.0, 'on_left': True, 'ball_mass': 6.0}),
    ('See_Saw', {'length': 16.0, 'on_left': False, 'ball_mass': 6.0}),
    ('Cannon', {'angle': 1.8326, 'force': 110.0}),
    ('Cannon', {'angle': 2.0944, 'force': 110.0}),
    ('Fan', {'angle': 1.5708, 'force': 60.0}),
    ('Belt', {'length': 10.0, 'vel': 1.0}),
    ('Belt', {'length': 10.0, 'vel': -2.0}),
    ('Fixed_Box', {'length': 5.0}),
    ('Bouncy_Ball', {'length': 3.0, 'elasticity': 0.8}),
    ('Bucket', {'angle': math.pi / 6, 'length': 7.0}),
    ('Funnel', {'angle': math.pi / 6, 'length': 7.0}),
    ('no_op', {}),
]


def _match(t, kind, attrs):
    if t.tool_type != kind:
        return False
    for key, val in attrs.items():
        if key == 'force' or key == 'vel' or key == 'on_left' or key == 'ball_mass':
            actual = (t.extra_info or {}).get(key)
        elif key == 'angle':
            actual = t.angle
        elif key == 'length':
            actual = t.length
        elif key == 'elasticity':
            actual = t.elasticity
        else:
            return False
        if actual is None or abs(float(actual) - float(val)) > 1e-4:
            return False
    return True


def curated_tools(tool_generator):
    found = []
    for kind, attrs in TOOL_SPECS:
        candidates = [t for t in tool_generator.tools if _match(t, kind, attrs)]
        if not candidates:
            raise ValueError('CREATE curated tool not found: %s %s' % (kind, attrs))
        # Prefer the first deterministic variant if several match.
        found.append(sorted(candidates, key=lambda t: t.tool_id)[0])
    return found


def allowed_actions(settings):
    from create_game.tool_gen import ToolGenerator
    generator = ToolGenerator(settings.gran_factor)
    return np.array([t.tool_id for t in curated_tools(generator)], dtype=np.int64)


def _floats(value):
    try:
        arr = np.asarray(value, dtype=float).reshape(-1)
        return [float(x) for x in arr]
    except Exception:
        return None


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('create dependency version mismatch: ' + name)
        directory = os.environ.get('CREATE_DIR', '/srv/create')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        commit_file = Path(os.environ.get('CREATE_COMMIT_FILE', '/srv/create_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != ENGINE_COMMIT:
            raise ValueError('create source commit pin mismatch; start with the pinned simulator source')
        import gym
        import create_game
        from create_game import CreateGameSettings
        from create_game.levels.lvl_config import register_json_str

        self.family = instance['family']
        if self.family == 'chain-expert':
            try:
                registered = self.instance['native_env_id'] in gym.envs.registration.registry.env_specs
            except Exception:
                registered = False
            if not registered:
                register_json_str(json.dumps(CHAIN_JSON))
        self.max_steps = int(instance['native_max_steps'])
        self.seed = int(instance.get('seed', 0))
        self.require_target_hit = bool(instance.get('require_target_hit', True))
        self.min_tools = int(instance.get('min_tools', 1))
        self.required_marker_goals = int(instance.get('required_marker_goals', 0))
        self.required_target_goals = int(instance.get('required_target_goals', 0))
        self.require_chain_order = bool(instance.get('require_chain_order', False))

        settings = CreateGameSettings(
            action_random_sample=False, action_set_size=None,
            get_allowed_actions_fn=allowed_actions,
            max_num_steps=max(1, self.max_steps - 1),
            high_res_width=336, high_res_height=336,
            screen_width=84, screen_height=84,
            render_width=84, render_height=84,
            with_subgoals=True,
        )
        self.env = gym.make(instance['native_env_id'])
        self.env.set_settings(settings)
        try:
            self.env.seed(self.seed)
        except Exception:
            pass
        self.env.reset()
        self.tools = self._describe_tools()
        self.steps = 0
        self.goal_hit = int(getattr(self.env, 'goal_hit', 0) > 0)
        self.target_hit = int(getattr(self.env, 'target_hit', 0) > 0)
        self.marker_hit_target = bool(getattr(getattr(self.env, 'marker_obj', None), 'shape', None)
                                      and getattr(self.env.marker_obj.shape, 'hit_target', False))
        self.goal_hit_step = 0 if self.goal_hit else None
        self.target_hit_step = 0 if self.target_hit else None
        self.marker_goal_hits = 0
        self.target_goal_hits = 0
        self.marker_goal_step = None
        self.target_goal_step = None
        self._marker_seen = set()
        self._target_seen = set()
        self.placed_tools = 0
        self.invalid_actions = 0
        self.blocked_actions = 0
        self.total_reward = 0.0
        self.ended = False
        self.native_done = False
        self.terminated = False
        self.truncated = False
        self._last_action = None
        self._last_frame = self._render()

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='text',
                                             native_truncation=True).to_dict(),
                'action_schema': {'type': 'string',
                                  'pattern': r'^[0-9]+ -?[0-9]+(?:\.[0-9]+)? -?[0-9]+(?:\.[0-9]+)?$',
                                  'max_length': 40},
                'observation': 'Native CREATE rendered image plus the frozen curated tool inventory, placed-tool count and remaining steps.'}

    def _describe_tools(self):
        inventory = list(getattr(self.env, 'inventory', []))
        out = []
        for index, tool_id in enumerate(inventory):
            t = self.env.tool_gen.tools[int(tool_id)]
            extra = {str(k): (float(v) if isinstance(v, (int, float, np.floating)) else v)
                     for k, v in (t.extra_info or {}).items()}
            out.append({'index': index, 'tool_id': int(tool_id), 'type': str(t.tool_type),
                        'label': str(t), 'angle': None if t.angle is None else float(t.angle),
                        'length': None if t.length is None else float(t.length),
                        'elasticity': None if t.elasticity is None else float(t.elasticity),
                        'extra': extra})
        return out

    def _render(self):
        frame = self.env.render('rgb_array_high')
        frame = np.asarray(frame)
        if frame.dtype != np.uint8:
            frame = np.clip(frame, 0, 255).astype(np.uint8)
        if frame.ndim == 2:
            frame = np.repeat(frame[:, :, None], 3, axis=2)
        return np.ascontiguousarray(frame)

    def _state(self):
        try:
            target = _floats(self.env.target_obj.body.position)
        except Exception:
            target = None
        try:
            marker = _floats(self.env.marker_obj.body.position)
        except Exception:
            marker = None
        tools = []
        for t in getattr(self.env, 'placed_tools', [])[-20:]:
            try:
                pos = _floats(t.body.position)
            except Exception:
                pos = _floats(getattr(t, 'pos', None))
            tools.append({'type': str(getattr(t, 'tool_type', type(t).__name__)), 'pos': pos})
        return {'adapter': 'create', 'family': self.family,
                'native_env_id': self.instance['native_env_id'],
                'inventory': [{'type': x['type'], 'tool_id': x['tool_id'], 'label': x['label']}
                              for x in self.tools],
                'target': target, 'marker': marker,
                'goal': _floats(getattr(self.env, 'goal_pos', None)),
                'goal_hit': self.goal_hit, 'target_hit': self.target_hit,
                'marker_hit_target': self.marker_hit_target,
                'marker_goals': self.marker_goal_hits,
                'target_goals': self.target_goal_hits,
                'placed_tools': len(getattr(self.env, 'placed_tools', [])),
                'steps': self.steps}

    def observe(self):
        frame = self._render()
        self._last_frame = frame
        return {'image_png_base64': png(frame),
                'image_height': int(frame.shape[0]), 'image_width': int(frame.shape[1]),
                'tools': self.tools,
                'steps_left': max(0, self.max_steps - self.steps),
                'placed_tools': len(getattr(self.env, 'placed_tools', []))}

    def _parse(self, action):
        if not isinstance(action, str):
            raise ValueError('CREATE action must be a string')
        parts = action.strip().split()
        if len(parts) != 3:
            raise ValueError('CREATE action must be "<tool_index> <x> <y>"')
        try:
            index = int(parts[0])
            x = float(parts[1])
            y = float(parts[2])
        except (TypeError, ValueError):
            raise ValueError('CREATE action has invalid numbers')
        if not 0 <= index < len(self.tools):
            raise ValueError('CREATE tool index out of range')
        if not (-1.0 <= x <= 1.0 and -1.0 <= y <= 1.0):
            raise ValueError('CREATE placement must be inside [-1, 1]')
        return index, x, y

    def _update_hits(self):
        env = self.env
        self.goal_hit = int(getattr(env, 'goal_hit', 0) > 0)
        self.target_hit = int(getattr(env, 'target_hit', 0) > 0)
        if self.goal_hit and self.goal_hit_step is None:
            self.goal_hit_step = self.steps
        if self.target_hit and self.target_hit_step is None:
            self.target_hit_step = self.steps
        marker = getattr(env, 'marker_obj', None)
        if marker is not None and getattr(marker.shape, 'hit_target', False):
            self.marker_hit_target = True
        tdone = list(getattr(env, 'done_target_sec_goals', []))
        mdone = list(getattr(env, 'done_marker_sec_goals', []))
        if len(tdone) > self.target_goal_hits:
            self.target_goal_hits = len(tdone)
            if self.target_goal_step is None:
                self.target_goal_step = self.steps
        if len(mdone) > self.marker_goal_hits:
            self.marker_goal_hits = len(mdone)
            if self.marker_goal_step is None:
                self.marker_goal_step = self.steps
        self.goal_hit = int(getattr(env, 'goal_hit', 0) > 0)
        self.placed_tools = len(getattr(env, 'placed_tools', []))

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        index, x, y = self._parse(action)
        self._last_action = action
        before_goal = self.goal_hit
        res = self.env.step([index, x, y])
        if len(res) == 4:
            obs, reward, done, info = res
        else:
            obs, reward, done, info = res[0], res[1], bool(res[2]), res[3]
        self.steps += 1
        reward = float(reward)
        self.total_reward += reward
        self.native_done = bool(done)
        self.invalid_actions = int(getattr(self.env, 'invalid_action_count', 0))
        self.blocked_actions = int(getattr(self.env, 'overlap_action_count', 0))
        self._update_hits()
        self._last_frame = self._render()
        self._last_reward = reward
        objective_terminal = self.goal_hit and self.success()
        budget_end = self.steps >= self.max_steps
        terminated = bool(self.native_done or objective_terminal or (self.goal_hit and not self.success()))
        truncated = bool(budget_end and not terminated)
        if terminated or truncated:
            self.ended = True
        self.terminated = terminated
        self.truncated = truncated
        return Transition(reward, terminated, truncated)

    def target_hit_ok(self):
        return bool(self.target_hit) if self.require_target_hit else True

    def chain_order_ok(self):
        if not self.require_chain_order:
            return True
        if self.marker_goal_step is None or self.target_goal_step is None or self.goal_hit_step is None:
            return False
        return (self.marker_goal_step <= self.target_goal_step <= self.goal_hit_step)

    def success(self):
        ok = (self.goal_hit == 1 and self.target_hit_ok()
              and self.placed_tools >= self.min_tools
              and self.invalid_actions == 0 and self.blocked_actions == 0
              and self.marker_goal_hits >= self.required_marker_goals
              and self.target_goal_hits >= self.required_target_goals
              and self.chain_order_ok())
        return bool(ok)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'goal_hit': int(self.goal_hit), 'target_hit': int(self.target_hit),
                'marker_hit_target': bool(self.marker_hit_target),
                'placed_tools': int(self.placed_tools), 'min_tools': self.min_tools,
                'marker_goal_hits': int(self.marker_goal_hits),
                'target_goal_hits': int(self.target_goal_hits),
                'marker_goals_required': self.required_marker_goals,
                'target_goals_required': self.required_target_goals,
                'chain_order_ok': bool(self.chain_order_ok()),
                'invalid_actions': int(self.invalid_actions),
                'blocked_actions': int(self.blocked_actions),
                'goal_hit_step': self.goal_hit_step,
                'target_hit_step': self.target_hit_step,
                'marker_goal_step': self.marker_goal_step,
                'target_goal_step': self.target_goal_step,
                'native_done': bool(self.native_done)}

    def fingerprint(self):
        return state_hash(self._state())

    def frame(self):
        frame = self._render()
        self._last_frame = frame
        return frame

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
