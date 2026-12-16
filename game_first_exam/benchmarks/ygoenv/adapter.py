"""Thin YGOEnv adapter: Yu-Gi-Oh! (ygopro) through the ygoenv envpool environment.

Upstream: sbl1996/ygo-agent at the pinned commit (unmodified ygoenv package).
The adapter wraps `ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', ...)`.
The agent controls seat 0 and sees the native observation dictionary (arrays
serialized as JSON lists) plus the legal option indices; the opponent seat is
driven by the frozen opponent policy of the exam (random / rule / pretrained).
A win is the native duel result: at the native ending, the final reward is from
the perspective of the player who acted last (ygoenv's documented convention).
The frozen initial_state_sha256 is a calibration placeholder: it is guaranteed to
mismatch the live fingerprint until the instance is recalibrated against a real
ygoenv build (fail closed, see the benchmark README).
"""
import importlib.metadata
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import state_hash

ENGINE_COMMIT = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


def _idx(value):
    if isinstance(value, np.ndarray):
        return value[0] if value.ndim else value
    if isinstance(value, (list, tuple)):
        return value[0] if value else value
    return value


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('ygoenv dependency version mismatch: ' + name)
        directory = os.environ.get('YGO_DIR', '/srv/ygo-agent')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        commit_file = Path(os.environ.get('YGO_COMMIT_FILE', '/srv/ygo_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != instance['engine_commit']:
            raise ValueError('ygoenv source commit pin mismatch; start with the pinned simulator source')
        self.opponent = instance['opponent']
        if self.opponent == 'pretrained':
            checkpoint = instance.get('opponent_checkpoint')
            if not checkpoint or not Path(checkpoint).is_file():
                raise ValueError('YGOEnv pretrained opponent checkpoint missing: ' + str(checkpoint))
            raise NotImplementedError(
                'YGOEnv pretrained opponent inference is not implemented yet: ship the pinned '
                'ygoai checkpoint and its inference path, then calibrate the task')
        self._rng = np.random.default_rng(int(instance['seed']))
        import ygoenv

        self.env = ygoenv.make(
            task_id=instance['native_env_id'], env_type='gymnasium', num_envs=1, num_threads=1,
            seed=int(instance['seed']), deck1=instance['deck1'], deck2=instance['deck2'],
            player=0, max_options=int(instance['max_options']),
            n_history_actions=int(instance['n_history_actions']),
            play_mode=instance['play_mode'], async_reset=False, verbose=False, record=False)
        obs, info = self.env.reset()
        self.obs = obs
        self.info = info
        self.seat = 0
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.ended = False
        self.native_done = False
        self.total_reward = 0.0
        self.winner = None
        self.final_reward = None
        self.battle_len = None
        self._acting = 0
        if self._to_play() != self.seat:
            self._advance_opponent()

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'max_length': 4},
                'observation': 'Native ygoenv observation dictionary serialized as JSON lists plus the legal option indices.'}

    def _to_play(self):
        return int(_idx(self.info['to_play']))

    def _num_options(self):
        return int(_idx(self.info['num_options']))

    def observe(self):
        return {'observation': _jsonable(self.obs),
                'legal_actions': list(range(self._num_options())),
                'to_play': self._to_play(), 'agent_seat': self.seat,
                'steps_left': max(0, self.max_steps - self.steps)}

    def _env_step(self, action):
        self._acting = self._to_play()
        res = self.env.step(np.asarray([int(action)], dtype=np.int32))
        if len(res) == 5:
            obs, rewards, terminated, truncated, info = res
            done = bool(_idx(terminated)) or bool(_idx(truncated))
        else:
            obs, rewards, done, info = res
            done = bool(_idx(done))
        self.obs, self.info = obs, info
        reward = float(_idx(rewards))
        self.total_reward += reward
        if done:
            self.native_done = True
            self.final_reward = float(_idx(self.info['r'])) if 'r' in self.info else self.total_reward
            if 'l' in self.info:
                self.battle_len = int(_idx(self.info['l']))
            self.winner = self._acting if self.final_reward > 0 else 1 - self._acting
            self.ended = True
        return done

    def _opponent_action(self):
        n = self._num_options()
        if self.opponent == 'random':
            return int(self._rng.integers(0, n))
        if self.opponent == 'rule':
            return 0   # frozen deterministic baseline; calibrate against a real rule policy
        raise ValueError('unsupported YGOEnv opponent: ' + self.opponent)

    def _advance_opponent(self):
        guard = 0
        while not self.ended and self._to_play() != self.seat:
            guard += 1
            if guard > 10000:
                raise RuntimeError('YGOEnv opponent did not yield the turn')
            self._env_step(self._opponent_action())

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        try:
            index = int(action)
        except (TypeError, ValueError):
            raise ValueError('action must be a legal option index')
        if not 0 <= index < self._num_options():
            raise ValueError('action outside the legal options')
        rewards_before = self.total_reward
        self._env_step(index)
        self.steps += 1
        if not self.ended:
            self._advance_opponent()
        truncated = False
        if not self.ended and self.steps >= self.max_steps:
            self.ended = True
            truncated = True
        return Transition(float(self.total_reward - rewards_before), bool(self.native_done), bool(truncated))

    def success(self):
        return bool(self.native_done and self.winner == 0)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'winner': self.winner, 'final_reward': self.final_reward,
                'battle_len': self.battle_len, 'native_done': self.native_done}

    def fingerprint(self):
        obs = self.obs
        keys = sorted(obs.keys()) if isinstance(obs, dict) else type(obs).__name__
        return state_hash({'adapter': 'ygoenv', 'family': self.instance['family'],
                           'steps': self.steps, 'to_play': self._to_play(),
                           'num_options': self._num_options(), 'obs_keys': keys,
                           'native_done': self.native_done, 'winner': self.winner,
                           'final_reward': self.final_reward,
                           'return': round(self.total_reward, 6)})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
