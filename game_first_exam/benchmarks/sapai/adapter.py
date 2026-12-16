"""Thin SAPAI Gym adapter: Super Auto Pets through the sapai-gym environment.

Upstream: alexdriedger/sapai-gym at the pinned commit plus manny405/sapai
(unmodified). The adapter wraps SuperAutoPetsEnv with a frozen, seeded
opponent generator and exposes the live player/shop state as JSON plus the
legal action indices; actions are a legal integer action index.
The frozen initial_state_sha256 is a calibration placeholder: it is guaranteed to
mismatch the live fingerprint until the instance is recalibrated against a real
sapai/sapai-gym installation (fail closed, see the benchmark README).
"""
import importlib.metadata
import os
import random
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import state_hash

SAPAI_COMMIT = 'e4c2496ded1f4f79cba1de9d10f2e7aaea11829a'
SAPAI_GYM_COMMIT = '8d7e317e3bdced94ac95f169895a9b0f9bb18494'
FAMILY_TARGETS = {'team-building': 1, 'arena-5wins': 5, 'arena-10wins': 10}


def _scalar(value):
    if isinstance(value, np.ndarray):
        return value.item() if value.ndim == 0 or value.size == 1 else value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('sapai dependency version mismatch: ' + name)
        directory = os.environ.get('SAPAI_DIR', '/srv/sapai')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        commit_file = Path(os.environ.get('SAPAI_COMMIT_FILE', '/srv/sapai_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != SAPAI_COMMIT:
            raise ValueError('sapai source commit pin mismatch; start with the pinned simulator source')
        from sapai_gym import SuperAutoPetsEnv
        from sapai_gym.opponent_gen.opponent_generators import (
            biggest_numbers_horizontal_opp_generator, random_opp_generator)

        seed = int(instance['opponent_seed'])
        random.seed(seed)
        np.random.seed(seed)
        opponent = instance['opponent']
        if opponent == 'random':
            generator = random_opp_generator
        elif opponent == 'biggest_numbers_horizontal':
            generator = biggest_numbers_horizontal_opp_generator
        else:
            raise ValueError('unsupported SAPAI opponent generator: ' + opponent)
        opponents = generator(25)
        self.env = SuperAutoPetsEnv(lambda num_turns: opponents, valid_actions_only=False)
        self.env.reset()
        self.opponent = opponent
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.target_wins = int(instance['target_wins'])
        self.ended = False
        self.native_done = False
        self.terminated = False
        self.truncated = False
        self.total_reward = 0.0
        self._wins = 0
        self._lives = 0
        self._turn = 0

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'max_length': 3},
                'observation': 'Live player/team/shop state as JSON plus the legal action indices.'}

    def _legal(self):
        return sorted(int(a) for a in self.env._avail_actions().keys())

    def _snapshot(self):
        player = self.env.player
        team = []
        for slot in getattr(player, 'team', []):
            pet = getattr(slot, 'pet', None)
            if pet is None or getattr(pet, 'name', 'pet-none') == 'pet-none':
                team.append(None)
            else:
                team.append({'name': getattr(pet, 'name', None),
                              'attack': float(getattr(pet, 'attack', 0)),
                              'health': float(getattr(pet, 'health', 0)),
                              'status': getattr(pet, 'status', None)})
        shop = []
        shop_obj = getattr(player, 'shop', None)
        for slot in getattr(shop_obj, 'shop_slots', []) or []:
            item = getattr(slot, 'item', None)
            shop.append({'slot_type': getattr(slot, 'slot_type', None),
                          'name': getattr(item, 'name', None),
                          'cost': getattr(slot, 'cost', None)})
        return {'gold': int(getattr(player, 'gold', 0)),
                'wins': int(getattr(player, 'wins', 0)),
                'lives': int(getattr(player, 'lives', 0)),
                'turn': int(getattr(player, 'turn', 0)),
                'team': team, 'shop': shop,
                'target_wins': self.target_wins,
                'steps_left': max(0, self.max_steps - self.steps)}

    def observe(self):
        return {'state': self._snapshot(), 'legal_actions': self._legal()}

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        try:
            index = int(action)
        except (TypeError, ValueError):
            raise ValueError('action must be a legal integer action index')
        if index not in self._legal():
            raise ValueError('action is not a legal SAPAI action')
        before = self.total_reward
        res = self.env.step(index)
        if len(res) == 5:
            obs, reward, terminated, truncated, info = res
            done = bool(_scalar(terminated)) or bool(_scalar(truncated))
        else:
            obs, reward, done, info = res
            done = bool(_scalar(done))
        self.steps += 1
        self.total_reward += float(_scalar(reward))
        self._wins = int(getattr(self.env.player, 'wins', 0))
        self._lives = int(getattr(self.env.player, 'lives', 0))
        self._turn = int(getattr(self.env.player, 'turn', 0))
        self.native_done = bool(done)
        objective = self._wins >= self.target_wins
        self.terminated = bool(self.native_done or objective)
        self.truncated = bool(not self.terminated and self.steps >= self.max_steps)
        self.ended = bool(self.terminated or self.truncated)
        return Transition(float(self.total_reward - before), self.terminated, self.truncated)

    def success(self):
        return bool(self._wins >= self.target_wins)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'wins': self._wins, 'lives': self._lives, 'turn': self._turn,
                'target_wins': self.target_wins, 'native_done': self.native_done}

    def fingerprint(self):
        player = self.env.player
        return state_hash({'adapter': 'sapai', 'family': self.instance['family'],
                           'steps': self.steps, 'wins': self._wins, 'lives': self._lives,
                           'turn': self._turn, 'gold': int(getattr(player, 'gold', 0)),
                           'terminated': self.terminated, 'native_done': self.native_done})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
