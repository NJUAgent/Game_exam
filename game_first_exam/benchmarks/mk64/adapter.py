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

        self._env_cls = MarioKartDiscreteEnv
        self.family = instance['family']
        self.character = instance['character']
        self.courses = list(instance.get('courses') or [instance['course']])
        self.phase_targets = list(instance.get('targets') or [])
        self.phases_total = len(self.courses)
        self.max_steps = int(instance['native_max_steps'])
        self.per_phase_budget = self.max_steps // self.phases_total
        self.steps = 0
        self.phase_index = -1
        self.phase_steps = 0
        self.phase_results = []
        self.total_reward = 0.0
        self.phase_reward = 0.0
        self.phase_max_lap = 1
        self.phase_last_lap = 1
        self.phase_done = False
        self.ended = False
        self.native_done = False
        self.truncated = False
        self.max_lap = 1
        self.last_lap = 1
        self.done = False
        self._start_phase(0)

    def _start_phase(self, index):
        self.phase_index = index
        self.course = self.courses[index]
        self.phase_steps = 0
        self.phase_reward = 0.0
        self.phase_max_lap = 1
        self.phase_last_lap = 1
        self.phase_done = False
        self.env = self._env_cls(character=self.character, course=self.course)
        self.obs = self.env.reset()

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
            return self.phase_last_lap

    def _phase_target(self):
        if self.family == 'luigi-target':
            return float(self.instance['target_time_s'])
        if self.family == 'three-courses':
            return float(self.phase_targets[self.phase_index]) if self.phase_targets else None
        return None

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        if action not in ACTIONS:
            raise ValueError('unknown Mario Kart 64 action: ' + str(action))
        obs, reward, done, info = self.env.step(ACTIONS.index(action))
        self.obs = obs
        self.steps += 1
        self.phase_steps += 1
        reward = float(reward)
        self.total_reward += reward
        self.phase_reward += reward
        self.phase_last_lap = self._lap()
        self.phase_max_lap = max(self.phase_max_lap, self.phase_last_lap)
        self.phase_done = bool(done)
        self.last_lap = self.phase_last_lap
        self.max_lap = self.phase_max_lap
        self.done = self.phase_done
        elapsed = self.phase_steps / FPS
        budget_hit = self.phase_steps >= self.per_phase_budget
        lap1_done = bool(self.family == 'luigi-lap1' and self.phase_max_lap >= 2)
        phase_over = bool(self.phase_done or budget_hit or lap1_done)
        if not phase_over:
            return Transition(reward, False, False)
        target = self._phase_target()
        if self.family == 'luigi-lap1':
            won = bool(self.phase_max_lap >= 2)
        elif self.family == 'luigi-3laps':
            won = bool(self.phase_done and self.phase_max_lap >= 3)
        else:
            won = bool(self.phase_done and self.phase_max_lap >= 3 and target is not None
                       and elapsed <= target + 1e-9)
        self.phase_results.append({'won': int(won), 'finished': int(self.phase_done),
                                   'max_lap': self.phase_max_lap, 'steps': self.phase_steps,
                                   'elapsed_seconds': round(elapsed, 3), 'target': target})
        if self.phase_index + 1 < self.phases_total:
            self._start_phase(self.phase_index + 1)
            return Transition(reward, False, False)
        self.ended = True
        objective_done = bool(self.phase_done or (self.family == 'luigi-lap1' and self.phase_max_lap >= 2))
        self.native_done = objective_done
        self.truncated = bool(not objective_done and budget_hit)
        return Transition(reward, objective_done, bool(not objective_done and budget_hit))

    def _race_finished(self):
        return bool(self.done)

    def _elapsed_seconds(self):
        return self.steps / FPS

    def success(self):
        if len(self.phase_results) < self.phases_total:
            return False
        if self.family == 'three-courses':
            return bool(all(r['won'] for r in self.phase_results))
        return bool(self.phase_results[-1]['won'])

    def metrics(self):
        success = int(self.success())
        last = self.phase_results[-1] if self.phase_results else {'max_lap': self.phase_max_lap,
                                                                  'elapsed_seconds': 0.0,
                                                                  'finished': int(self.phase_done)}
        elapsed = sum(float(r['elapsed_seconds']) for r in self.phase_results) if self.phases_total > 1 else float(last['elapsed_seconds'])
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'lap': self.last_lap, 'max_lap': self.max_lap,
                'race_finished': bool(self.phase_done),
                'elapsed_seconds': round(elapsed, 3),
                'target_time_s': self.instance.get('target_time_s'),
                'courses_played': len(self.phase_results), 'courses_total': self.phases_total,
                'courses_won': sum(r['won'] for r in self.phase_results),
                'native_done': bool(self.native_done)}

    def fingerprint(self):
        return state_hash({'adapter': 'mk64', 'family': self.family,
                           'character': self.character, 'courses': list(self.courses),
                           'targets': list(self.phase_targets),
                           'course': self.course, 'steps': 0,
                           'lap': self.last_lap, 'max_lap': self.max_lap,
                           'race_finished': bool(self.phase_done), 'done': self.phase_done})

    def frame(self):
        return self._rgb()

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
