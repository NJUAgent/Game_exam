"""Thin CREATE adapter: Chain REAction Tool Environment (clvrai/create).

The adapter wraps the deterministic native CREATE Gym levels (Push, Cannon,
Seesaw and a frozen multi-stage Chain JSON level built on the CREATE JSON
format).  The agent sees the native 84x84 observation plus the sampled
tool inventory, and submits one textual placement ``"<tool_index> <x> <y>"``.
The engine is pinned at the upstream commit; the initial state hash is
calibrated from a real run.
"""
import importlib.metadata
import json
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

ENGINE_COMMIT = '8d180cbdca01f4561655b889e82325a387afbeb6'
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
        from create_game import CreateGameSettings
        from create_game.levels.lvl_config import register_json_str

        self.family = instance['family']
        if (self.family == 'chain-expert' and instance['native_env_id']
                not in gym.envs.registration.registry.env_specs):
            register_json_str(json.dumps(CHAIN_JSON))
        self.max_steps = instance['native_max_steps']
        self.require_chain_order = instance['require_chain_order']
        # Both construction and reset sample from the upstream full_clean
        # train split. gen_action_set uses global NumPy, not the supplied RNG.
        seed = instance['seed']
        random.seed(seed)
        np.random.seed(seed)
        self.env = gym.make(instance['native_env_id'])
        self.env.set_settings(CreateGameSettings())
        self.env.seed(seed)
        random.seed(seed)
        np.random.seed(seed)
        self._observation = self.env.reset()
        if self.env.max_num_steps + 1 != self.max_steps or len(self.env.inventory) != 40:
            self.env.close()
            raise ValueError('unexpected CREATE engine limits or inventory')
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
        self.placed_tools = 0
        self.invalid_actions = 0
        self.blocked_actions = 0
        self.total_reward = 0.0
        self.ended = False
        self.native_done = False

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='text',
                                             native_truncation=False).to_dict(),
                'action_schema': {'type': 'string',
                                  'pattern': r'^[0-9]+ -?[0-9]+(?:\.[0-9]+)? -?[0-9]+(?:\.[0-9]+)?$',
                                  'max_length': 40},
                'observation': 'Native CREATE 84x84 image plus the sampled 40-entry inventory, placed-tool count and remaining steps.'}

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

    def _state(self):
        marker = getattr(self.env, 'marker_obj', None)
        return {'adapter': 'create', 'family': self.family,
                'native_env_id': self.instance['native_env_id'],
                'inventory': [int(i) for i in self.env.inventory],
                'target': list(self.env.target_obj.body.position),
                'marker': None if marker is None else list(marker.body.position),
                'goal': list(self.env.goal_pos),
                'level': CHAIN_JSON if self.family == 'chain-expert' else None,
                'goal_hit': self.goal_hit, 'target_hit': self.target_hit,
                'marker_goals': self.marker_goal_hits,
                'target_goals': self.target_goal_hits,
                'placed_tools': self.placed_tools, 'steps': self.steps}

    def observe(self):
        frame = self._observation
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
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError('CREATE placement must have finite coordinates')
        return index, x, y

    def is_legal_action(self, action):
        try:
            self._parse(action)
        except ValueError:
            return False
        return True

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
        self.placed_tools = len(getattr(env, 'placed_tools', []))

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        index, x, y = self._parse(action)
        self._observation, reward, done, _ = self.env.step([index, x, y])
        self.steps += 1
        reward = float(reward)
        self.total_reward += reward
        self.native_done = bool(done)
        self.invalid_actions = int(getattr(self.env, 'invalid_action_count', 0))
        self.blocked_actions = int(getattr(self.env, 'overlap_action_count', 0))
        self._update_hits()
        # CREATE keeps advancing after contact with its permanent goal.
        # Retain goal_hit_step independently of the Gym four-tuple's done.
        self.ended = self.native_done
        return Transition(reward, self.native_done)

    def chain_order_ok(self):
        if not self.require_chain_order:
            return True
        if self.marker_goal_step is None or self.target_goal_step is None or self.goal_hit_step is None:
            return False
        return (self.marker_goal_step <= self.target_goal_step <= self.goal_hit_step)

    def success(self):
        return bool(self.goal_hit and self.chain_order_ok())

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'goal_hit': int(self.goal_hit), 'target_hit': int(self.target_hit),
                'marker_hit_target': bool(self.marker_hit_target),
                'placed_tools': int(self.placed_tools),
                'marker_goal_hits': int(self.marker_goal_hits),
                'target_goal_hits': int(self.target_goal_hits),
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
        # Only the recorder consumes the high-resolution render. Never
        # regenerate public observations from this audit view.
        return np.ascontiguousarray(self.env.render('rgb_array_high'))

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
