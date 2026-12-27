"""Thin EvoGym adapter: Evolution Gym soft-robot tasks with a frozen robot body.

The adapter wraps the native EvoGym v2 environments (Walker, Catcher,
PlatformJumper, Climber) with fixed vx bodies and deterministic initial states,
exposes the native numeric observation vector plus task progress, and accepts a
text vector of actuator targets in [0.6, 1.6].  Success is checked by the
adapter/verifier from recorded task events, not from a native success flag.
"""
from collections import deque
import importlib.metadata
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from contracts import Capabilities, Transition
from encoding import state_hash

ENGINE_COMMIT = 'f63c649c688adda1accad5f86731aad96606388a'
TASKS = {
    'walker-easy': 'Walker-v0',
    'catcher-medium': 'Catcher-v0',
    'platformjumper-hard': 'PlatformJumper-v0',
    'climber-expert': 'Climber-v2',
}
BODIES = {
    'jumper3x3': np.array([[3, 3, 3], [4, 0, 4], [4, 0, 4]], dtype=int),
    'climber5x5': np.array([[3] * 5, [4] * 5, [4] * 5, [4] * 5, [3] * 5], dtype=int),
    'body2x3': np.array([[3, 4, 3], [1, 1, 1]], dtype=int),
    'tray6x6': np.array([[1, 0, 0, 0, 0, 1]] * 3 + [[1] * 6, [4] * 6, [3] * 6], dtype=int),
}


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('evogym dependency version mismatch: ' + name)
        commit_file = Path(os.environ.get('EVOGYM_COMMIT_FILE', '/srv/evogym_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != ENGINE_COMMIT:
            raise ValueError('evogym source commit pin mismatch; start with the pinned simulator source')
        import gymnasium as gym
        import evogym.envs

        self.family = instance['family']
        if self.family not in TASKS or instance['native_env_id'] != TASKS[self.family]:
            raise ValueError('unsupported EvoGym family/default env')
        self.body_profile = instance['body_profile']
        if self.body_profile not in BODIES:
            raise ValueError('unsupported EvoGym body profile')
        self.body = BODIES[self.body_profile].copy()
        self.seed = int(instance.get('seed', 0))
        self.max_steps = int(instance['native_max_steps'])
        self.target_x = instance.get('target_x')
        self.target_height = instance.get('target_height')
        self.min_height = instance.get('min_height')
        self.hold_steps = instance.get('hold_steps')
        self.native_env_id = instance['native_env_id']
        self.mode = {
            'walker-easy': 'walker', 'catcher-medium': 'catcher',
            'platformjumper-hard': 'platform', 'climber-expert': 'climber',
        }[self.family]
        self._gym = gym
        import random
        random.seed(self.seed)
        self.env = gym.make(self.native_env_id, body=self.body, render_mode='rgb_array')
        self._random = random
        self._seed_before_reset()
        obs, info = self.env.reset(seed=self.seed)
        self._u = self.env.unwrapped
        self.action_dim = int(self.env.action_space.shape[0])
        self.obs = np.asarray(obs, dtype=float)
        self.steps = 0
        self.total_reward = 0.0
        self.robot_com = self._com('robot')
        self.package_com = self._com('package') if self.mode == 'catcher' else None
        self.initial_robot = list(self.robot_com)
        self.initial_package = None if self.package_com is None else list(self.package_com)
        self.max_com_x = float(self.robot_com[0])
        self.max_com_y = float(self.robot_com[1])
        self.min_com_y = float(self.robot_com[1])
        self.max_com_x = max(self.max_com_x, float(self.robot_com[0]))
        self.best_hold_streak = 0
        self.hold_streak = 0
        self.descended = False
        self.package_y = None if self.package_com is None else float(self.package_com[1])
        self.crossing = None
        if self.mode == 'catcher':
            # Follow the same two material points even when the tray deforms.
            x, y = self._u.object_pos_at_time(0, 'robot')
            self.tray_indices = [np.flatnonzero(np.isclose(x, edge) & np.isclose(y, 0.4)).item()
                                 for edge in (2.3, 2.7)]
            self.catch_samples = []
            self.in_position = False
            self.dropped = False
        self.support_window = deque(maxlen=self.hold_steps)
        self.success_flag = False
        self.ended = False
        self.native_done = False
        self.native_terminated = False
        self.native_truncated = False
        self.terminated = False
        self.truncated = False
        self._last_action = None
        self._last_frame = None

    def _seed_before_reset(self):
        import random
        random.seed(self.seed)

    def _com(self, name):
        try:
            return np.mean(self._u.object_pos_at_time(self._u.get_time(), name), axis=1)
        except Exception:
            return np.zeros(2, dtype=float)

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text',
                                             native_truncation=True).to_dict(),
                'action_schema': {'type': 'string',
                                  'pattern': r'^-?[0-9]+(?:\.[0-9]+)?(?: -?[0-9]+(?:\.[0-9]+)?)*$',
                                  'max_length': 512},
                'observation': 'Native EvoGym numeric observation vector (state-json-v1) plus robot/package progress and remaining steps.'}

    def _snapshot(self):
        return {'adapter': 'evogym', 'family': self.family,
                'native_env_id': self.native_env_id, 'body_profile': self.body_profile,
                'body': self.body.tolist(), 'seed': self.seed,
                'action_dim': self.action_dim, 'target_x': self.target_x,
                'target_height': self.target_height, 'min_height': self.min_height,
                'hold_steps': self.hold_steps,
                'robot_com': [float(x) for x in self.robot_com],
                'package_com': None if self.package_com is None else [float(x) for x in self.package_com],
                'time': int(self._u.get_time()), 'steps': self.steps,
                'max_com_x': self.max_com_x, 'max_com_y': self.max_com_y,
                'best_hold_streak': self.best_hold_streak, 'descended': self.descended}

    def observe(self):
        data = {'observation': [float(x) for x in self.obs],
                'action_dim': self.action_dim,
                'steps_left': max(0, self.max_steps - self.steps),
                'time': int(self._u.get_time()),
                'robot_com': [float(x) for x in self.robot_com],
                'max_com_x': self.max_com_x, 'max_com_y': self.max_com_y}
        if self.mode == 'catcher':
            data.update({'package_com': None if self.package_com is None else [float(x) for x in self.package_com],
                         'hold_streak': self.hold_streak, 'best_hold_streak': self.best_hold_streak,
                         'min_height': self.min_height, 'hold_steps': self.hold_steps})
            data.update(target_x=self.target_x, descended=self.descended, in_position=self.in_position,
                        dropped=self.dropped, tray=self._tray(), package_bottom=self._package_bottom())
        elif self.mode == 'walker':
            data['target_x'] = self.target_x
        elif self.mode in ('platform', 'climber'):
            left, right, bottom = self._bounds()
            data.update(robot_left=left, robot_right=right, robot_bottom=bottom,
                        hold_steps=self.hold_steps, hold_streak=self.hold_streak,
                        min_height=self.min_height)
            if self.mode == 'platform':
                data.update(target_x=self.target_x, gap_cleared=self.crossing is not None)
            else:
                data['target_height'] = self.target_height
        return data

    def _parse(self, action):
        if not isinstance(action, str):
            raise ValueError('EvoGym action must be a string of actuator values')
        parts = action.strip().split()
        if len(parts) != self.action_dim:
            raise ValueError('EvoGym action must contain exactly %d actuator values' % self.action_dim)
        try:
            values = [float(p) for p in parts]
        except ValueError:
            raise ValueError('EvoGym action contains invalid numbers')
        for v in values:
            if not math.isfinite(v) or v < 0.6 or v > 1.6:
                raise ValueError('EvoGym actuator values must be finite and within [0.6, 1.6]')
        return np.asarray(values, dtype=float)

    def _bounds(self):
        x, y = self._u.object_pos_at_time(self._u.get_time(), 'robot')
        return float(x.min()), float(x.max()), float(y.min())

    def _update_support(self, x, y):
        left, right, bottom = self._bounds()
        self.support_window.append([x, y, left, right, bottom])
        if self.mode == 'platform':
            # The gap spans x = 2.0 to 2.1 m. The landing surface is at y = 0.8 m.
            if self.crossing is None and 2.0 <= x <= 2.1 and bottom > 0.81:
                self.crossing = [self.steps, x, bottom]
            supported = (self.crossing is not None and x >= self.target_x
                         and left >= 2.1 and right <= 3.1
                         and abs(bottom - self.min_height) <= 0.01)
        else:
            supported = (y >= self.target_height and bottom >= self.min_height
                         and left <= 0.105 and right >= 0.595)
        self.hold_streak = self.hold_streak + 1 if supported else 0
        self.best_hold_streak = max(self.best_hold_streak, self.hold_streak)

    def _tray(self):
        vertices = self._u.object_pos_at_time(self._u.get_time(), 'robot')
        return vertices[:, self.tray_indices].T.tolist()

    def _package_bottom(self):
        return float(self._u.object_pos_at_time(self._u.get_time(), 'package')[1].min())

    def _update_catch(self, x):
        self.package_com = self._com('package')
        px, self.package_y = map(float, self.package_com)
        bottom = self._package_bottom()
        (left, ly), (right, ry) = self._tray()
        self.catch_samples.append([x, px, self.package_y, bottom, left, ly, right, ry])
        # Lock in the approach before the falling package can push the robot.
        if not self.descended and self.package_y < 1.0:
            self.descended = True
            self.in_position = x >= self.target_x
        self.dropped |= bottom <= 0.12
        held = (self.in_position and not self.dropped and self.package_y >= self.min_height
                and left <= px <= right and abs(ly - ry) <= 0.02
                and abs(bottom - (ly + ry) / 2) <= 0.01)
        self.hold_streak = self.hold_streak + 1 if held else 0
        self.best_hold_streak = max(self.best_hold_streak, self.hold_streak)

    def _update_progress(self):
        self.robot_com = self._com('robot')
        x, y = float(self.robot_com[0]), float(self.robot_com[1])
        self.max_com_x = max(self.max_com_x, x)
        self.max_com_y = max(self.max_com_y, y)
        self.min_com_y = min(self.min_com_y, y)
        if self.mode in ('platform', 'climber'):
            self._update_support(x, y)
        elif self.mode == 'catcher':
            self._update_catch(x)

    def _success_condition(self):
        if self.mode == 'walker':
            return self.max_com_x >= float(self.target_x)
        if self.mode == 'catcher':
            return self.hold_streak >= self.hold_steps
        if self.mode == 'platform':
            return self.hold_streak >= self.hold_steps and self.min_com_y >= 0.4
        if self.mode == 'climber':
            return self.hold_streak >= self.hold_steps
        return False

    def is_legal_action(self, action):
        try:
            self._parse(action)
        except ValueError:
            return False
        return True

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        values = self._parse(action)
        self._last_action = action
        obs, reward, terminated, truncated, info = self.env.step(values)
        self.obs = np.asarray(obs, dtype=float)
        self.steps += 1
        reward = float(reward)
        self.total_reward += reward
        self.native_terminated = bool(terminated)
        self.native_truncated = bool(truncated)
        self.native_done = bool(terminated or truncated)
        self._update_progress()
        self._last_frame = None
        self.success_flag = bool(self._success_condition()) and not self.native_terminated
        objective_terminal = self.success_flag
        terminated_flag = bool(objective_terminal or self.native_terminated)
        truncated_flag = bool(not terminated_flag and (self.native_truncated or self.steps >= self.max_steps))
        self.terminated = terminated_flag
        self.truncated = truncated_flag
        if terminated_flag or truncated_flag:
            self.ended = True
        return Transition(reward, terminated_flag, truncated_flag)

    def _fallback_frame(self):
        img = Image.new('RGB', (600, 300), (18, 22, 32))
        dr = ImageDraw.Draw(img)
        dr.text((12, 10), 'EVOGYM %s - STATE DISPLAY' % self.instance.get('env_id', ''), fill=(220, 230, 245))
        dr.text((12, 36), 'robot com %.3f, %.3f  steps %d' % (self.robot_com[0], self.robot_com[1], self.steps), fill=(220, 230, 245))
        dr.text((12, 58), 'native renderer unavailable; see benchmark README', fill=(180, 190, 210))
        return np.asarray(img, dtype=np.uint8)

    def frame(self):
        try:
            raw = self.env.render()
            if raw is not None:
                arr = np.asarray(raw)
                if arr.dtype != np.uint8:
                    arr = np.clip(arr, 0, 255).astype(np.uint8)
                if arr.ndim == 3:
                    img = Image.fromarray(arr).resize((600, 300), Image.LANCZOS)
                    return np.asarray(img, dtype=np.uint8)
        except Exception:
            pass
        return self._fallback_frame()

    def success(self):
        return bool(self.success_flag)

    def metrics(self):
        success = int(self.success())
        evidence = {}
        if self.mode == 'catcher':
            evidence['catch_samples'] = list(self.catch_samples)
        if self.mode in ('platform', 'climber'):
            evidence['support_window'] = list(self.support_window)
            if self.mode == 'platform':
                evidence['crossing'] = self.crossing
        return {**evidence, 'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward, 'action_dim': self.action_dim,
                'robot_com_x': float(self.robot_com[0]), 'robot_com_y': float(self.robot_com[1]),
                'max_com_x': float(self.max_com_x), 'max_com_y': float(self.max_com_y),
                'min_com_y': float(self.min_com_y),
                'target_x': self.target_x, 'target_height': self.target_height,
                'min_height': self.min_height, 'hold_steps': self.hold_steps,
                'package_x': None if self.package_com is None else float(self.package_com[0]),
                'package_y': self.package_y, 'hold_streak': int(self.hold_streak),
                'best_hold_streak': int(self.best_hold_streak), 'descended': bool(self.descended),
                'native_done': bool(self.native_done),
                'native_terminated': bool(self.native_terminated),
                'native_truncated': bool(self.native_truncated)}

    def fingerprint(self):
        return state_hash(self._snapshot())

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
