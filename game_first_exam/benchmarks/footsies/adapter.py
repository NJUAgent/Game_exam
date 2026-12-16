"""Thin FootsiesGym adapter: HiFight's Footsies through the footsies-gym environment.

Upstream: como-research/FootsiesGym at the pinned commit (footsies-gym 1.2.0;
GPL-3.0). The adapter wraps the C backend of `footsiesgym.make(...)` (the
bit-identical in-process port) as a single-game PettingZoo environment, plays
seat `p1` with the agent's action and drives seat `p2` with the exam's frozen
rule opponent. It exposes the agent's structured state features (own and
public opponent state) as JSON and accepts the six native discrete actions.
The frozen initial_state_sha256 is a calibration placeholder: it is guaranteed
to mismatch the live fingerprint until the instance is recalibrated against a
real footsies-gym build (fail closed, see the benchmark README).
"""
import importlib.metadata
import json
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import state_hash

ACTIONS = ['none', 'back', 'forward', 'attack', 'back_attack', 'forward_attack']
AGENT = 'p1'
OPPONENT = 'p2'
ENGINE_COMMIT = 'f0c36a81686b409a427e05ced0098ed5c65b78ad'


def _flag(value):
    if isinstance(value, np.ndarray):
        return bool(value.ravel()[0]) if value.size else False
    if isinstance(value, (list, tuple)):
        return bool(value[0]) if value else False
    return bool(value)


def _value(value):
    if isinstance(value, np.ndarray):
        return value.ravel()[0] if value.size else 0.0
    if isinstance(value, (list, tuple)):
        return value[0] if value else 0.0
    return value


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('footsies dependency version mismatch: ' + name)
        import footsiesgym

        self._footsiesgym = footsiesgym
        feature_file = Path(footsiesgym.__file__).resolve().parent / 'footsies' / 'feature_indices.json'
        self._features = json.loads(feature_file.read_text())
        self.opponent = instance['opponent']
        self.env = footsiesgym.make(
            backend=instance['backend'], device='cpu', headless=True,
            max_t=int(instance['native_max_steps']), frame_skip=int(instance['frame_skip']),
            action_delay=int(instance['action_delay']), use_special_charge_action=False,
            return_fight_state_in_infos=True)
        obs, infos = self.env.reset()
        self.obs = obs
        self.infos = infos
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.ended = False
        self.native_done = False
        self.truncated = False
        self.total = {AGENT: 0.0, OPPONENT: 0.0}
        self.winner = None

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Per-agent structured fight state as JSON (own and public opponent features).'}

    def _vector(self):
        return np.asarray(self.obs[AGENT], dtype=np.float64).ravel()

    def _state(self):
        vec = self._vector()
        state = {}
        for name, meta in self._features.items():
            chunk = vec[meta['start']:meta['start'] + meta['length']]
            state[name] = float(chunk[0]) if meta['length'] == 1 else [float(x) for x in chunk]
        state['t'] = self.steps
        return state

    def observe(self):
        return {'state': self._state(), 'legal_actions': list(ACTIONS),
                'agent': AGENT, 'opponent': self.opponent}

    def _dx(self, state):
        try:
            return abs(float(state['player_position_x']) - float(state['opponent_player_position_x']))
        except Exception:
            return 99.0

    def _opponent_action(self, state):
        dx = self._dx(state)
        if self.opponent == 'attack':
            return 3   # ATTACK
        if self.opponent == 'counter':
            if float(state.get('opponent_is_in_hit_stun', 0.0)) > 0.5 or dx <= 1.0:
                return 3
            if dx <= 2.5:
                return 2   # FORWARD
            return 0       # NONE
        if self.opponent == 'competitive':
            if dx <= 1.0:
                return 5   # FORWARD_ATTACK
            if float(state.get('opponent_is_in_hit_stun', 0.0)) > 0.5:
                return 3
            if dx <= 3.0:
                return 2   # FORWARD
            return 0
        raise ValueError('unsupported FootsiesGym opponent: ' + self.opponent)

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        if action not in ACTIONS:
            raise ValueError('unknown FootsiesGym action: ' + str(action))
        state_before = self._state()
        result = self.env.step({AGENT: ACTIONS.index(action),
                               OPPONENT: self._opponent_action(state_before)})
        obs, rewards, terminateds, truncateds, infos = result
        self.obs, self.infos = obs, infos
        self.steps += 1
        r1 = float(_value(rewards[AGENT]))
        r2 = float(_value(rewards[OPPONENT]))
        self.total[AGENT] += r1
        self.total[OPPONENT] += r2
        term = _flag(terminateds[AGENT])
        trunc = _flag(truncateds[AGENT])
        if term or trunc:
            self.native_done = bool(term)
            self.truncated = bool(trunc and not term)
            self.ended = True
            if self.total[AGENT] > self.total[OPPONENT]:
                self.winner = AGENT
            elif self.total[OPPONENT] > self.total[AGENT]:
                self.winner = OPPONENT
        elif self.steps >= self.max_steps:
            self.ended = True
            self.truncated = True
        return Transition(r1, bool(term), bool(trunc))

    def success(self):
        return bool(self.winner == AGENT)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total[AGENT],
                'p1_reward': self.total[AGENT], 'p2_reward': self.total[OPPONENT],
                'winner': self.winner, 'native_done': self.native_done}

    def fingerprint(self):
        vec = self._vector()
        return state_hash({'adapter': 'footsies', 'family': self.instance['family'],
                           'steps': self.steps,
                           'p1_x': round(float(vec[self._features['player_position_x']['start']]), 4),
                           'p1_health': round(float(vec[self._features['vital_health']['start']]), 4),
                           'p2_x': round(float(vec[self._features['opponent_player_position_x']['start']]), 4),
                           'p2_health': round(float(vec[self._features['opponent_vital_health']['start']]), 4),
                           'winner': self.winner, 'ended': self.ended})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
