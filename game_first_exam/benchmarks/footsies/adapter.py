"""Thin FootsiesGym adapter: HiFight's Footsies through the footsies-gym environment.

Upstream: como-research/FootsiesGym at the pinned commit (footsies-gym 1.2.0;
GPL-3.0). The adapter wraps the C backend of `footsiesgym.make(...)` (the
bit-identical in-process port) as a single-game PettingZoo environment, plays
seat `p1` with the agent's action and drives seat `p2` with the exam's frozen
opponent policy. The observation is the native per-agent info dictionary (the
named `p1_*`/`p2_*` state fields) serialized to JSON, plus the action list.
The frozen initial_state_sha256 is a calibration placeholder until the instance
is recalibrated against a real footsies-gym run (fail closed, see the benchmark
README).

The `counter` and `competitive` opponents use the upstream hand-coded Footsies
BattleAI (`footsiesgym.footsies.game.footsies_bot.FootsiesBot`); a trained
policy opponent for the competitive exam is a TODO (the rule AI is a placeholder).
"""
import importlib.metadata
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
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


def _plain(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('footsies dependency version mismatch: ' + name)
        import footsiesgym
        from footsiesgym.footsies.game import constants
        from footsiesgym.footsies.game.footsies_bot import FootsiesBot

        self._constants = constants
        self.opponent = instance['opponent']
        np.random.seed(int(instance['seed']))
        self._bot = (FootsiesBot(frame_skip=int(instance['frame_skip']))
                     if self.opponent in ('counter', 'competitive') else None)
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
        self._last_action = None

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Per-agent structured fight state as JSON (native named state fields of both fighters).'}

    def _info(self):
        infos = self.infos
        if isinstance(infos, dict):
            for key in (AGENT, 'p1', 'player_1'):
                value = infos.get(key)
                if isinstance(value, dict):
                    return value
        return {}

    def _state(self):
        info = self._info()
        state = {k: _plain(v) for k, v in info.items() if not isinstance(v, (dict, list, tuple))}
        state['t'] = self.steps
        return state

    def observe(self):
        return {'state': self._state(), 'legal_actions': list(ACTIONS),
                'agent': AGENT, 'opponent': self.opponent}

    def _fight_state(self, side='p2'):
        state = self._info()
        if 'distance_x' in state:
            return state
        AI = self._constants.ActionID
        pid = 'p1' if side == 'p1' else 'p2'
        oid = 'p2' if side == 'p1' else 'p1'
        opp_action = state.get(oid + '_current_action_id')
        return {
            'distance_x': abs(float(state.get('p1_position_x', 0.0)) - float(state.get('p2_position_x', 0.0))),
            'is_opponent_damage': opp_action == AI.DAMAGE,
            'is_opponent_guard_break': opp_action == AI.GUARD_BREAK,
            'is_opponent_blocking': opp_action in (AI.GUARD_CROUCH, AI.GUARD_STAND, AI.GUARD_M),
            'is_opponent_normal_attack': opp_action in (AI.N_ATTACK, AI.B_ATTACK),
            'is_opponent_special_attack': opp_action in (AI.N_SPECIAL, AI.B_SPECIAL),
            'is_facing_right': bool(state.get(pid + '_is_face_right', 1)),
        }

    @staticmethod
    def _to_env_action(game_action, facing_right):
        """Convert a game-space FootsiesBot action (LEFT/RIGHT/ATTACK bits) to the
        env's facing-relative EnvActions index."""
        action = int(game_action)
        if action == 3:
            return 3   # ATTACK
        if action in (1, 2, 4, 5):
            left = action in (1, 4)
            forward = (not left) if facing_right else left
            if action in (4, 5):
                return 5 if forward else 4
            return 2 if forward else 1
        return 0

    def _opponent_action(self):
        if self.opponent == 'attack':
            return 3   # frozen always-attack policy
        if self.opponent in ('counter', 'competitive'):
            fight = self._fight_state('p2')
            game_action = self._bot.get_next_input(0, 'p2', fight)
            return self._to_env_action(_value(game_action), bool(fight.get('is_facing_right', True)))
        raise ValueError('unsupported FootsiesGym opponent: ' + self.opponent)

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        if action not in ACTIONS:
            raise ValueError('unknown FootsiesGym action: ' + str(action))
        self._last_action = action
        result = self.env.step({AGENT: ACTIONS.index(action),
                                OPPONENT: self._opponent_action()})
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


    def frame(self):
        """Live audit-video frame: authored state visualisation (observation is state-only)."""
        W, H = 640, 360
        img = Image.new('RGB', (W, H), (16, 20, 28))
        dr = ImageDraw.Draw(img)
        def f(sz):
            try:
                return ImageFont.load_default(size=sz)
            except Exception:
                return ImageFont.load_default()
        f13, f11, f18 = f(13), f(11), f(18)
        dr.text((12, 10), 'FootsiesGym ' + str(self.instance.get('env_id', '')) + ' - live audit visualisation (state-only, not native game pixels)', font=f13, fill=(255, 235, 150))
        dr.text((12, 32), 'footsies-gym 1.2.0 C backend; p1 = agent; opponent = ' + str(self.opponent), font=f11, fill=(180, 200, 230))
        dr.rectangle([16, 58, W - 16, H - 46], fill=(26, 34, 46), outline=(80, 90, 110))
        dr.line([16, 268, W - 16, 268], fill=(90, 100, 120), width=3)
        st = self._info()
        p1x = float(st.get('p1_position_x', 0.0) or 0.0)
        p2x = float(st.get('p2_position_x', 0.0) or 0.0)
        def bar(x, y, w, frac, col):
            frac = max(0.0, min(1.0, float(frac)))
            dr.rectangle([x, y, x + w, y + 14], fill=(50, 50, 58), outline=(200, 200, 200))
            if frac > 0:
                dr.rectangle([x + 1, y + 1, x + 1 + int((w - 2) * frac), y + 13], fill=col)
        bar(28, 64, 240, st.get('p1_vital_health', 0) or 0, (70, 140, 240))
        bar(W - 268, 64, 240, st.get('p2_vital_health', 0) or 0, (240, 140, 60))
        dr.text((28, 82), 'p1 health %s guard %s' % (st.get('p1_vital_health'), st.get('p1_guard_health')), font=f11, fill=(170, 195, 235))
        dr.text((W - 268, 82), 'p2 health %s guard %s' % (st.get('p2_vital_health'), st.get('p2_guard_health')), font=f11, fill=(235, 195, 170))
        def fighter(x, col, label):
            xs = int(W / 2 + x * 46)
            xs = max(34, min(W - 60, xs))
            dr.rectangle([xs - 14, 180, xs + 14, 268], fill=col, outline=(245, 245, 245), width=2)
            dr.ellipse([xs - 10, 160, xs + 10, 186], fill=(245, 220, 190), outline=(30, 30, 30))
            dr.text((xs - 12, 270), label, font=f11, fill=(235, 235, 235))
        fighter(p1x, (70, 130, 230), 'p1')
        fighter(p2x, (230, 120, 50), 'p2')
        dr.text((W // 2 - 30, 205), 'dx=%.2f' % abs(p1x - p2x), font=f11, fill=(220, 220, 220))
        dr.text((24, 300), 'step %d  last action %s  p1 reward %.3f' % (self.steps, getattr(self, '_last_action', None), self.total[AGENT]), font=f13, fill=(235, 235, 235))
        if self.ended:
            win = self.winner == AGENT
            dr.rectangle([W - 260, 130, W - 30, 190], fill=(18, 60, 30) if win else (90, 30, 30), outline=(255, 220, 120), width=3)
            dr.text((W - 248, 142), 'RESULT: ' + ('WIN' if win else ('DRAW' if self.winner is None else 'LOSS')), font=f18, fill=(255, 240, 170))
        dr.rectangle([0, H - 20, W, H], fill=(18, 18, 22))
        dr.text((8, H - 18), 'live audit video - authored state visualisation; recording never decides the grade', font=f11, fill=(190, 190, 200))
        return np.asarray(img, dtype=np.uint8)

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
        state = self._info()
        return state_hash({'adapter': 'footsies', 'family': self.instance['family'],
                           'steps': self.steps,
                           'p1_x': _plain(state.get('p1_position_x')),
                           'p1_health': _plain(state.get('p1_vital_health')),
                           'p2_x': _plain(state.get('p2_position_x')),
                           'p2_health': _plain(state.get('p2_vital_health')),
                           'winner': self.winner, 'ended': self.ended})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
