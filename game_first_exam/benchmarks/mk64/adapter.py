"""Thin Mario Kart 64 adapter: gym-mupen64plus Luigi Raceway with the 12-action discrete controller.

Upstream: bzier/gym-mupen64plus at the pinned commit (unmodified MarioKart64
environments). The adapter wraps MarioKartDiscreteEnv (character and course
frozen by the instance). The agent sees the live emulator screen as a PNG and
submits one of the 12 discrete joystick/button actions. A Mario Kart 64 ROM
(user supplied, not redistributed) and a working mupen64plus + display are
required; the frozen instance names the course. The frozen
initial_state_sha256 is a calibration placeholder: it is guaranteed to mismatch
the live fingerprint until the instance is recalibrated against a real
emulator and ROM (fail closed, see the benchmark README).
"""
import importlib.metadata
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

ACTIONS = ['noop', 'straight', 'brake', 'back_up', 'soft_left', 'left', 'hard_left',
           'extreme_left', 'soft_right', 'right', 'hard_right', 'extreme_right']
ENGINE_COMMIT = '61228ff1d028f0eaf7215bd4446aee6ff7883951'
FPS = 60.0   # calibration TODO: the native frame cadence must be measured


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('mk64 dependency version mismatch: ' + name)
        directory = os.environ.get('MK64_DIR', '/srv/gym-mupen64plus')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        commit_file = Path(os.environ.get('MK64_COMMIT_FILE', '/srv/gym_mupen64plus_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != instance['engine_commit']:
            raise ValueError('mk64 source commit pin mismatch; start with the pinned simulator source')
        from gym_mupen64plus.envs.MarioKart64.discrete_envs import MarioKartDiscreteEnv

        self.env = MarioKartDiscreteEnv(character=instance['character'], course=instance['course'])
        self.obs = self.env.reset()
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.ended = False
        self.total_reward = 0.0
        self.max_lap = 1
        self.last_lap = 1
        self.done = False

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Live mupen64plus screen as PNG (native emulator frame).'}

    def _rgb(self):
        rgb = np.asarray(self.obs)
        if rgb.dtype != np.uint8:
            rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        if rgb.ndim == 2:
            rgb = np.repeat(rgb[:, :, None], 3, axis=2)
        return np.ascontiguousarray(rgb[:240] if rgb.shape[0] > 240 else rgb)

    def observe(self):
        rgb = self._rgb()
        return {'image_png_base64': png(rgb), 'image_height': int(rgb.shape[0]),
                'image_width': int(rgb.shape[1])}

    def _lap(self):
        try:
            return int(self.env._get_lap())
        except Exception:
            return self.last_lap

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        obs, reward, done, info = self.env.step(ACTIONS.index(action))
        self.obs = obs
        self.steps += 1
        self.total_reward += float(reward)
        self.last_lap = self._lap()
        self.max_lap = max(self.max_lap, self.last_lap)
        self.done = bool(done)
        terminated = self.done
        truncated = (not terminated) and self.steps >= self.max_steps
        self.ended = bool(terminated or truncated)
        return Transition(float(reward), terminated, truncated)

    def _race_finished(self):
        return bool(self.done)

    def _elapsed_seconds(self):
        return self.steps / FPS

    def success(self):
        family = self.instance['family']
        if family == 'luigi-lap1':
            return self.max_lap >= 2
        if family == 'luigi-3laps':
            return self._race_finished() and self.max_lap >= 3
        target = self.instance['target_time_s']
        return bool(self._race_finished() and self.max_lap >= 3 and self._elapsed_seconds() <= target + 1e-9)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'lap': self.last_lap, 'max_lap': self.max_lap,
                'race_finished': self._race_finished(),
                'elapsed_seconds': round(self._elapsed_seconds(), 3),
                'target_time_s': self.instance['target_time_s']}

    def fingerprint(self):
        return state_hash({'adapter': 'mk64', 'course': self.instance['course'],
                           'character': self.instance['character'], 'steps': self.steps,
                           'lap': self.last_lap, 'max_lap': self.max_lap,
                           'race_finished': self._race_finished(), 'done': self.done})

    def frame(self):
        return self._rgb()

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
