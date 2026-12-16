"""Thin YGOEnv adapter: Yu-Gi-Oh! (ygopro) through the ygoenv envpool environment.

Upstream: sbl1996/ygo-agent at the pinned commit (unmodified ygoenv package).
The adapter calls `ygoenv.ygopro.init_module` with the pinned card database,
code list and deck directory (as ygoai's init_ygopro does) and wraps
`ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', ...)` with player=0.
`play_mode` freezes the opponent seat inside the native engine: `random` for
the Blue-Eyes exam, `bot` (the native GreedyAI) for the mirror match; the
RL-challenge exam's pretrained opponent is a TODO and fails closed. The
observation is the native observation dictionary (arrays serialized to JSON)
plus the legal option indices. A win is the native duel result: in bot/random
modes the final reward is relative to the agent seat (player=0). The pinned
initial_state_sha256 is a real calibrated digest of the frozen start state from
the pinned ygoenv build; a different build fails closed until recalibrated.
"""
import importlib.metadata
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import state_hash

ENGINE_COMMIT = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'
OBS_KEYS = ('cards_', 'global_', 'actions_', 'h_actions_', 'mask_')


def _jsonable(value):
    if isinstance(value, np.ndarray):
        if value.ndim and value.shape[0] == 1:
            return value[0].tolist()
        return value.tolist()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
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
        import ygoenv
        from ygoenv.ygopro import init_module

        root = Path(directory)
        db_path = root / 'assets/locale/en/cards.cdb'
        code_list = root / 'scripts/code_list.txt'
        decks = {p.stem: str(p) for p in (root / 'assets/deck').glob('*.ydk')}
        for name in (instance['deck1'], instance['deck2']):
            if name not in decks:
                raise ValueError('unknown YGOEnv deck: ' + str(name))
        init_module(str(db_path), str(code_list), decks)
        self.env = ygoenv.make(
            task_id=instance['native_env_id'], env_type='gymnasium', num_envs=1, num_threads=1,
            seed=int(instance['seed']), deck1=instance['deck1'], deck2=instance['deck2'],
            player=0, max_options=int(instance['max_options']),
            n_history_actions=int(instance['n_history_actions']),
            play_mode=instance['play_mode'], async_reset=False, verbose=False, record=False)
        obs, info = self.env.reset()
        self.obs = obs
        self.info = info
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.ended = False
        self.native_done = False
        self.total_reward = 0.0
        self.winner = None
        self.final_reward = None
        self.win_reason = None

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'max_length': 4},
                'observation': 'Native ygoenv observation dictionary (cards_/global_/actions_/h_actions_/mask_) as JSON plus the legal option indices.'}

    def _num_options(self):
        return int(_idx(self.info['num_options']))

    def observe(self):
        return {'observation': {k: _jsonable(self.obs[k]) for k in OBS_KEYS if k in self.obs},
                'legal_actions': list(range(self._num_options())),
                'to_play': int(_idx(self.info.get('to_play', 0))),
                'agent_seat': 0,
                'steps_left': max(0, self.max_steps - self.steps)}

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        try:
            index = int(action)
        except (TypeError, ValueError):
            raise ValueError('action must be a legal option index')
        if not 0 <= index < self._num_options():
            raise ValueError('action outside the legal options')
        res = self.env.step(np.asarray([index], dtype=np.int32))
        if len(res) == 5:
            obs, rewards, terminated, truncated, info = res
            done = bool(_idx(terminated)) or bool(_idx(truncated))
        else:
            obs, rewards, done, info = res
            done = bool(_idx(done))
        self.obs, self.info = obs, info
        self.steps += 1
        reward = float(_idx(rewards))
        self.total_reward += reward
        if done:
            self.native_done = True
            self.final_reward = self.total_reward
            self.winner = 0 if self.final_reward > 0 else 1
            if 'win_reason' in self.info:
                self.win_reason = int(_idx(self.info['win_reason']))
            self.ended = True
        elif self.steps >= self.max_steps:
            self.ended = True
        truncated = self.ended and not self.native_done
        return Transition(reward, bool(self.native_done), bool(truncated))

    def success(self):
        return bool(self.native_done and self.final_reward is not None and self.final_reward > 0)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'final_reward': self.final_reward, 'winner': self.winner,
                'win_reason': self.win_reason, 'native_done': self.native_done}

    def fingerprint(self):
        obs = self.obs
        summary = {}
        if isinstance(obs, dict):
            for k in OBS_KEYS:
                if k in obs:
                    summary[k] = int(np.asarray(obs[k]).sum())
        return state_hash({'adapter': 'ygoenv', 'family': self.instance['family'],
                           'steps': self.steps, 'to_play': int(_idx(self.info.get('to_play', 0))),
                           'num_options': self._num_options(),
                           'obs': summary, 'terminated': self.native_done,
                           'winner': self.winner})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
