"""FootsiesGym 1.2.0 C backend, P1 observations and frozen P2 policies.

The pinned source commit identifies the engine core. The wheel supplies the
single-environment fight-state API. The video is a schematic state rendering.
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



# ---- authored pixel-art display (state visualisation, not emulator pixels) ----
WHITE = (250, 250, 248)
BLACK = (20, 20, 22)

FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    '-': ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
    '/': ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ':': ["00000", "00110", "00110", "00000", "00110", "00110", "00000"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    '(': ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ')': ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    '&': ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    '+': ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def pixel_text(dr, x, y, s, scale=1, fill=BLACK, center=None):
    s = str(s).upper()
    width = len(s) * 6 * scale
    if center is not None:
        x = int(center - width / 2)
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    dr.rectangle([x + gx * scale, y + gy * scale,
                                  x + gx * scale + scale - 1, y + gy * scale + scale - 1], fill=fill)
        x += 6 * scale


def _clip(v, lo, hi):
    return max(lo, min(hi, float(v)))


def _bone(dr, a, b, width=9):
    dr.line([a, b], fill=BLACK, width=width)
    dr.line([a, b], fill=WHITE, width=max(2, width - 4))
    dr.ellipse([a[0] - width / 2, a[1] - width / 2, a[0] + width / 2, a[1] + width / 2], fill=WHITE, outline=BLACK, width=2)
    dr.ellipse([b[0] - width / 2, b[1] - width / 2, b[0] + width / 2, b[1] + width / 2], fill=WHITE, outline=BLACK, width=2)


def _head(dr, cx, cy, r=10):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=BLACK, width=2)
    dr.line([cx - r + 1, cy - 3, cx + r - 1, cy - 3], fill=BLACK, width=2)
    # headband tails
    dr.line([cx - r, cy - 3, cx - r - 5, cy - 7], fill=BLACK, width=2)
    dr.line([cx - r, cy - 3, cx - r - 5, cy], fill=BLACK, width=2)


def _fighter(dr, x, ground, facing, pose='stand'):
    """Hollow black-outline karate fighter, drawn with bone capsules."""
    f = 1 if facing > 0 else -1

    def P(px, py):
        return (x + px * f, ground + py)

    if pose == 'attack':
        hip = P(0, -18)
        _bone(dr, hip, P(-10, 0), 9)
        _bone(dr, hip, P(12, 0), 9)
        _bone(dr, P(2, -36), hip, 10)
        _bone(dr, P(2, -34), P(20, -32), 8)      # front arm punch
        _bone(dr, P(2, -34), P(-8, -24), 8)      # back arm
        _head(dr, P(6, -44)[0], P(6, -44)[1], 10)
    elif pose == 'crouch':
        hip = P(0, -10)
        _bone(dr, hip, P(-12, 1), 9)
        _bone(dr, hip, P(12, 1), 9)
        _bone(dr, P(0, -24), hip, 10)
        _bone(dr, P(0, -23), P(-9, -14), 8)
        _bone(dr, P(0, -23), P(9, -16), 8)
        _head(dr, P(0, -31)[0], P(0, -31)[1], 10)
    elif pose == 'back':
        hip = P(-2, -18)
        _bone(dr, hip, P(-8, 0), 9)
        _bone(dr, hip, P(6, 0), 9)
        _bone(dr, P(-3, -36), hip, 10)
        _bone(dr, P(-3, -34), P(6, -28), 8)
        _bone(dr, P(-3, -34), P(-12, -30), 8)
        _head(dr, P(-5, -44)[0], P(-5, -44)[1], 10)
    elif pose == 'jump':
        hip = P(0, -26)
        _bone(dr, hip, P(-10, -12), 9)
        _bone(dr, hip, P(9, -14), 9)
        _bone(dr, P(0, -44), hip, 10)
        _bone(dr, P(0, -42), P(-10, -36), 8)
        _bone(dr, P(0, -42), P(10, -38), 8)
        _head(dr, P(0, -52)[0], P(0, -52)[1], 10)
    else:  # stand guard
        hip = P(0, -18)
        _bone(dr, hip, P(-9, 0), 9)
        _bone(dr, hip, P(9, 0), 9)
        _bone(dr, P(0, -36), hip, 10)
        _bone(dr, P(0, -35), P(-9, -26), 8)
        _bone(dr, P(-9, -26), P(-4, -38), 8)
        _bone(dr, P(0, -35), P(9, -28), 8)
        _bone(dr, P(9, -28), P(6, -40), 8)
        _head(dr, P(0, -44)[0], P(0, -44)[1], 10)
    dr.line([P(-11, 1), P(-3, 1)], fill=BLACK, width=3)
    dr.line([P(3, 1), P(11, 1)], fill=BLACK, width=3)


def _shield(dr, x, y, filled):
    pts = [(x, y), (x + 14, y), (x + 14, y + 8), (x + 7, y + 15), (x, y + 8)]
    dr.polygon(pts, fill=WHITE)
    dr.line(pts + [pts[0]], fill=BLACK, width=2)
    if filled:
        dr.rectangle([x + 4, y + 3, x + 10, y + 8], fill=BLACK)
    else:
        dr.rectangle([x + 4, y + 3, x + 10, y + 8], fill=WHITE, outline=BLACK, width=1)


def _pose_for(action, hp):
    if hp is not None and float(hp) <= 0:
        return 'crouch'
    a = str(action or 'none')
    if 'attack' in a:
        return 'attack'
    if a in ('back',):
        return 'back'
    if a.startswith('jump'):
        return 'jump'
    if a in ('none', 'back', 'forward') or a == '':
        return 'stand'
    return 'stand'


def render(view):
    """Draw an 800x480 RGB frame from a state view dict."""
    W, H = 400, 240
    img = Image.new('RGB', (W, H), WHITE)
    dr = ImageDraw.Draw(img)
    # stage border
    dr.rounded_rectangle([6, 6, 394, 184], radius=12, outline=BLACK, width=4)
    # top shields (guard pips) & center status
    p1_guard = int(round(_clip(view.get('p1_guard', 0) or 0, 0, 3)))
    p2_guard = int(round(_clip(view.get('p2_guard', 0) or 0, 0, 3)))
    for i in range(3):
        _shield(dr, 22 + i * 20, 14, i < p1_guard)
        _shield(dr, 340 + i * 20, 14, i < p2_guard)
    if view.get('ended'):
        status = 'TIME' if view.get('timeout') else 'K.O.'
    elif view.get('steps', 0) <= 1 and view.get('ready', False):
        status = 'READY'
    else:
        status = 'FIGHT'
    pixel_text(dr, 0, 20, status, scale=3, center=200)
    # fighters
    ground = 168
    p1x = 200 + _clip(view.get('p1_x', 0) or 0, -8, 8) * 22
    p2x = 200 + _clip(view.get('p2_x', 0) or 0, -8, 8) * 22
    p1x = _clip(p1x, 45, 355)
    p2x = _clip(p2x, 45, 355)
    _fighter(dr, int(p2x), ground, -1, _pose_for(view.get('p2_action'), view.get('p2_hp')))
    _fighter(dr, int(p1x), ground, 1, _pose_for(view.get('p1_action'), view.get('p1_hp')))
    # bottom HUD
    dr.rectangle([0, 184, W, 184], fill=BLACK)
    dr.rounded_rectangle([140, 185, 260, 213], radius=3, fill=BLACK)
    pixel_text(dr, 0, 192, 'FOOTSIES', scale=2, fill=WHITE, center=200)
    h1 = _clip(view.get('p1_hp', 0) or 0, 0, 1)
    h2 = _clip(view.get('p2_hp', 0) or 0, 0, 1)
    for i in range(3):
        dr.rectangle([38 + i * 16, 186, 50 + i * 16, 196], outline=BLACK, width=2, fill=BLACK if h1 > 0 else WHITE)
        dr.rectangle([314 + i * 16, 186, 326 + i * 16, 196], outline=BLACK, width=2, fill=BLACK if h2 > 0 else WHITE)
    pixel_text(dr, 0, 200, 'P1', scale=2, center=64)
    pixel_text(dr, 0, 200, 'P2', scale=2, center=336)
    # caption strip
    dr.rectangle([0, 225, W, H], fill=BLACK)
    pixel_text(dr, 6, 229, view.get('caption', 'FOOTSIESGym'), scale=1, fill=WHITE)
    # upscale x2 nearest -> crisp pixel art
    return img.resize((W * 2, H * 2), Image.NEAREST)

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
        import footsiesgym  # noqa: F401 - fail at construction if the pinned package is missing
        from footsiesgym.footsies.game import constants
        from footsiesgym.footsies.game.footsies_bot import FootsiesBot

        self._constants = constants
        self.opponent = instance['opponent']
        plan = instance.get('opponents')
        self.phase_plan = list(plan) if plan else [instance['opponent']]
        self.phase_max_steps = int(instance['phase_max_steps'])
        self.phases_total = len(self.phase_plan)
        self.max_steps = int(instance['native_max_steps'])
        self.wins_required = int(instance['wins_required'])
        self.hide_opponent = bool(instance.get('hide_opponent'))
        self.seed = int(instance['seed'])
        self.backend = instance['backend']
        self.frame_skip = int(instance['frame_skip'])
        self.action_delay = int(instance['action_delay'])
        self.phase_index = -1
        self.phase_steps = 0
        self.phase_strategy = None
        self.phase_results = []
        self.steps = 0
        self.total = {AGENT: 0.0, OPPONENT: 0.0}
        self.phase_total = {AGENT: 0.0, OPPONENT: 0.0}
        self.ended = False
        self.native_done = False
        self.truncated = False
        self.winner = None
        self._last_action = None
        self._bot = None
        self._rng = None
        self._start_phase(0)

    def _make_env(self):
        import footsiesgym
        return footsiesgym.make(
            backend=self.backend, device='cpu', headless=True,
            max_t=self.phase_max_steps, frame_skip=self.frame_skip,
            action_delay=self.action_delay, use_special_charge_action=False,
            return_fight_state_in_infos=True)

    def _start_phase(self, phase):
        from footsiesgym.footsies.game.footsies_bot import FootsiesBot

        if self.phase_index >= 0:
            self.env.close()
        self.phase_index = phase
        self.phase_steps = 0
        self.phase_strategy = self.phase_plan[phase]
        self.phase_total = {AGENT: 0.0, OPPONENT: 0.0}
        self._rng = np.random.default_rng(self.seed * 1009 + phase * 97 + 17)
        np.random.seed(self.seed * 131 + phase * 53 + 7)
        self._bot = (FootsiesBot(frame_skip=self.frame_skip)
                     if self.phase_strategy in ('counter', 'competitive', 'strong', 'bait') else None)
        self.env = self._make_env()
        obs, infos = self.env.reset()
        self.obs, self.infos = obs, infos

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
        # The debug info also contains P2-only features from encode_private.
        private = {'p2_special_attack_progress', 'p2_would_next_forward_input_dash',
                   'p2_would_next_backward_input_dash'}
        state = {k: _plain(v) for k, v in info.items()
                 if k not in private and not isinstance(v, (dict, list, tuple))}
        state['t'] = self.steps
        return state

    def _display_opponent(self):
        if self.hide_opponent:
            return 'hidden'
        if self.phase_strategy in ('counter', 'competitive'):
            return 'counter'
        return self.phase_strategy

    def observe(self):
        return {'state': self._state(), 'features': np.asarray(self.obs[AGENT]).reshape(-1).tolist(), 'legal_actions': list(ACTIONS),
                'agent': AGENT, 'opponent': self._display_opponent(),
                'phase': self.phase_index + 1, 'phases_total': self.phases_total,
                'phase_wins': [r['win'] for r in self.phase_results],
                'wins_required': self.wins_required}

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
            return 3
        if action in (1, 2, 4, 5):
            left = action in (1, 4)
            forward = (not left) if facing_right else left
            if action in (4, 5):
                return 5 if forward else 4
            return 2 if forward else 1
        return 0

    def _opponent_action(self):
        strategy = self.phase_strategy
        if strategy == 'attack':
            return 3
        if strategy == 'random':
            return int(self._rng.integers(0, 6))
        if strategy in ('counter', 'competitive', 'strong', 'bait'):
            fight = self._fight_state('p2')
            game_action = self._bot.get_next_input(0, 'p2', fight)
            return self._to_env_action(_value(game_action), bool(fight.get('is_facing_right', True)))
        fight = self._fight_state('p2')
        dx = float(fight.get('distance_x', 0.0))
        facing = bool(fight.get('is_facing_right', True))
        forward = 2 if facing else 1
        back = 1 if facing else 2
        if strategy == 'fsm_attack':
            if dx > 2.2:
                return self._to_env_action(forward, facing)
            return 3
        if strategy == 'fsm_defend':
            p1_attacking = bool(fight.get('is_opponent_normal_attack') or fight.get('is_opponent_special_attack'))
            if p1_attacking and dx < 2.4:
                return self._to_env_action(back, facing)
            if dx < 1.4:
                return self._to_env_action(back, facing)
            if dx > 3.6:
                return self._to_env_action(forward, facing)
            if dx <= 2.6 and (self.phase_steps % 5 == 0):
                return 3
            return 0
        raise ValueError('unsupported FootsiesGym opponent: ' + str(strategy))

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
        self.phase_steps += 1
        r1 = float(_value(rewards[AGENT]))
        r2 = float(_value(rewards[OPPONENT]))
        self.total[AGENT] += r1
        self.total[OPPONENT] += r2
        self.phase_total[AGENT] += r1
        self.phase_total[OPPONENT] += r2
        term = _flag(terminateds[AGENT])
        trunc = _flag(truncateds[AGENT]) or self.phase_steps >= self.phase_max_steps
        phase_win = bool(term and self.phase_total[AGENT] > self.phase_total[OPPONENT])
        if term or trunc:
            self.phase_results.append({'win': int(phase_win), 'terminated': int(bool(term)),
                                       'steps': self.phase_steps, 'p1': self.phase_total[AGENT],
                                       'p2': self.phase_total[OPPONENT]})
            if self.phase_index + 1 < self.phases_total:
                self._start_phase(self.phase_index + 1)
                return Transition(r1, False, False)
            self.ended = True
            self.native_done = bool(term)
            self.truncated = bool(trunc and not term)
            if phase_win:
                self.winner = AGENT
            elif term and self.phase_total[OPPONENT] > self.phase_total[AGENT]:
                self.winner = OPPONENT
            return Transition(r1, bool(term), bool(trunc and not term))
        return Transition(r1, False, False)

    def frame(self):
        """Live audit-video frame: B/W pixel-art Footsies stage drawn from the live state."""
        info = self._info()
        def val(key, default=0.0):
            return _value(info.get(key, default))
        view = {
            'env_id': self.instance.get('env_id', ''), 'opponent': self._display_opponent(),
            'steps': self.steps, 'ready': self.phase_steps <= 1,
            'p1_x': val('p1_position_x'), 'p2_x': val('p2_position_x'),
            'p1_hp': val('p1_vital_health'), 'p2_hp': val('p2_vital_health'),
            'p1_guard': val('p1_guard_health'), 'p2_guard': val('p2_guard_health'),
            'p1_action': 'attack' if val('p1_current_action_id') in (100, 105, 110, 115) else 'none',
            'p2_action': 'attack' if val('p2_current_action_id') in (100, 105, 110, 115) else 'none',
            'timeout': self.truncated,
            'ended': self.ended, 'winner': self.winner,
            'caption': 'LIVE AUDIT - FOOTSIESGYM 1.2.0 C - GAME %d/%d - STEP %d' % (
                self.phase_index + 1, self.phases_total, self.steps),
        }
        return np.asarray(render(view), dtype=np.uint8)

    def success(self):
        if len(self.phase_results) < self.phases_total:
            return False
        return bool(sum(r['win'] for r in self.phase_results) >= self.wins_required)

    def metrics(self):
        wins = sum(r['win'] for r in self.phase_results)
        terminated = sum(r['terminated'] for r in self.phase_results)
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total[AGENT],
                'p1_reward': self.total[AGENT], 'p2_reward': self.total[OPPONENT],
                'phases_played': len(self.phase_results), 'phases_total': self.phases_total,
                'phases_won': wins, 'phases_terminated': terminated,
                'wins_required': self.wins_required,
                'phase_results': list(self.phase_results),
                'winner': (None if not self.ended or self.total[AGENT] == 0
                           else AGENT if self.total[AGENT] > 0 else OPPONENT),
                'native_done': bool(self.native_done)}

    def fingerprint(self):
        if self.steps:
            return state_hash({'step': self.steps, 'observation': self.observe()})
        state = self._info()
        summary = {}
        for key in ('p1_position_x', 'p2_position_x', 'p1_vital_health', 'p2_vital_health',
                    'p1_guard_health', 'p2_guard_health'):
            if key in state and not isinstance(state[key], (dict, list, tuple)):
                summary[key] = round(float(state[key]), 4)
        return state_hash({'adapter': 'footsies', 'family': self.instance['family'],
                           'seed': self.seed, 'steps': 0,
                           'phase_plan': list(self.phase_plan),
                           'phase_max_steps': self.phase_max_steps,
                           'obs': summary})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
