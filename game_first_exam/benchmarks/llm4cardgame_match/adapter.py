"""Native card matches. Only the server may start the next scheduled hand."""
import copy
import hashlib
import importlib.util
import importlib.metadata
import json
from pathlib import Path
import random
import sys

import numpy as np

from contracts import Capabilities, Transition
from encoding import state_hash
from single_hand import Adapter as RLCardAdapter, audit_value

VENDOR = Path(__file__).resolve().parent / 'vendor'
sys.path.insert(0, str(VENDOR))
from douzero.env.game import GameEnv

_renderer_spec = importlib.util.spec_from_file_location('_card_replay_renderer', Path(__file__).with_name('card_renderer.py'))
_renderer = importlib.util.module_from_spec(_renderer_spec)
_renderer_spec.loader.exec_module(_renderer)

ROLES = ('landlord', 'landlord_down', 'landlord_up')


def seed_for(master, hand, label):
    return int.from_bytes(hashlib.sha256(f'{master}:{hand}:{label}'.encode()).digest()[:8], 'big') & (2**63-1)


def verify_source():
    manifest = json.loads((VENDOR / 'SOURCE.json').read_text())
    if manifest['commit'] != '718a5c920bf3361e34178a38f3b80458e176b351':
        raise ValueError('DouZero source commit mismatch')
    for name, digest in manifest['files'].items():
        if hashlib.sha256((VENDOR / name).read_bytes()).hexdigest() != digest:
            raise ValueError('DouZero source file mismatch: ' + name)


class PendingPlayer:
    def __init__(self):
        self.action = None

    def act(self, infoset):
        if self.action is None:
            raise RuntimeError('missing native action')
        action, self.action = self.action, None
        return action


class DouHand:
    def __init__(self, role, seed, opponent_seed):
        self.role = role
        self.players = {r: PendingPlayer() for r in ROLES}
        self.env = GameEnv(self.players)
        self.rng = np.random.RandomState([seed & 0xffffffff, seed >> 32])
        self.opponent_rng = random.Random(opponent_seed)
        # Keep the unchanged rule agent's fallback RNG local to this hand.
        spec = importlib.util.spec_from_file_location('_frozen_douzero_rule', VENDOR / 'douzero/evaluation/rlcard_agent.py')
        self.rules = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.rules)
        self.rules.random = self.opponent_rng
        self.opponents = {r: self.rules.RLCardAgent(r) for r in ROLES}
        deck = [rank for rank in range(3, 15) for _ in range(4)] + [17]*4 + [20, 30]
        self.rng.shuffle(deck)
        deal = {'landlord': sorted(deck[:20]), 'landlord_up': sorted(deck[20:37]),
                'landlord_down': sorted(deck[37:54]), 'three_landlord_cards': sorted(deck[17:20])}
        self.env.card_play_init(deal)
        self.ended = False
        self.decisions = 0
        self.total_return = 0.0
        self._advance()
        self.last_observation = self.observe()

    def controlled(self):
        return self.env.acting_player_position == 'landlord' if self.role == 'landlord' else self.env.acting_player_position != 'landlord'

    @staticmethod
    def encode(action):
        return json.dumps(action, separators=(',', ':'))

    def _advance(self):
        for _ in range(162):
            if self.env.game_over or self.controlled():
                return
            role = self.env.acting_player_position
            info = copy.deepcopy(self.env.game_infoset)
            # The unchanged rule policy needs only its own information set.
            info.all_handcards = None
            action = self.opponents[role].act(info)
            self.players[role].action = action
            self.env.step()
        raise RuntimeError('opponent turn loop exceeded native card-play bound')

    def validate_action(self, action):
        try:
            cards = json.loads(action)
        except (ValueError, TypeError):
            raise ValueError('expected a legal JSON card array') from None
        if self.ended or not isinstance(cards, list) or any(type(v) is not int for v in cards):
            raise ValueError('expected integer cards')
        if cards not in self.env.game_infoset.legal_actions:
            raise ValueError('illegal card combination')

    def observe(self):
        if self.ended:
            result = copy.deepcopy(self.last_observation)
            result['legal_actions'] = []
            result['terminal_payoff'] = self.total_return
            return result
        info = self.env.game_infoset
        fields = ('player_position', 'player_hand_cards', 'other_hand_cards', 'last_move',
                  'played_cards', 'num_cards_left_dict', 'bomb_num', 'card_play_action_seq')
        result = {key: copy.deepcopy(getattr(info, key)) for key in fields}
        # Native DouZero concatenates per-seat sorted hands. Publishing that
        # order plus public hand sizes would reveal each rival's allocation.
        result['other_hand_cards'] = sorted(info.other_hand_cards)
        result['legal_actions'] = [self.encode(a) for a in info.legal_actions]
        self.last_observation = copy.deepcopy(result)
        return result

    def step(self, action):
        self.validate_action(action)
        self.observe()
        role = self.env.acting_player_position
        self.players[role].action = json.loads(action)
        self.env.step()
        self.decisions += 1
        self._advance()
        self.ended = bool(self.env.game_over)
        if self.ended:
            self.total_return = float(self.env.player_utility_dict[self.role])
        return Transition(self.total_return if self.ended else 0.0, terminated=self.ended)

    def fingerprint(self):
        game = {key: value for key, value in vars(self.env).items() if key != 'players'}
        return state_hash({'game': audit_value(game), 'rng': audit_value(self.rng),
                           'opponent_rng': self.opponent_rng.getstate(), 'decisions': self.decisions})

    def close(self):
        pass


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for package, version in instance['engine_versions'].items():
            if importlib.metadata.version(package) != version:
                raise ValueError('native card dependency mismatch: ' + package)
        verify_source()
        self.completed = self.wins = self.decisions = self.native_steps = 0
        self.total_return = 0.0
        self.scores = []
        self.hand_results = []
        self.last_result = None
        self.child = self._new_hand()

    def _new_hand(self):
        seed = seed_for(self.instance['seed'], self.completed, 'deal')
        opponent = seed_for(self.instance['opponent_seed'], self.completed, 'opponent')
        if self.instance['env_id'] == 'doudizhu':
            return DouHand(self.instance['controlled_role'], seed, opponent)
        child = {**self.instance, 'seed': seed, 'opponent_seed': opponent,
                 'controlled_player': 0}
        return RLCardAdapter(child, allow_initial_terminal=True)

    def spec(self):
        game = self.instance['env_id']
        if game == 'doudizhu':
            pattern = r'\[[0-9, ]*\]'
        elif game == 'uno':
            pattern = r'(?:[rgby]-(?:[0-9]|skip|reverse|draw_2|wild|wild_draw_4)|draw|continue)'
        elif game == 'gin-rummy':
            pattern = r'(?:[0-9]{1,3}|continue)'
        elif game == 'no-limit-holdem':
            pattern = r'(?:FOLD|CHECK_CALL|RAISE_HALF_POT|RAISE_POT|ALL_IN|continue)'
        else:
            pattern = r'(?:call|raise|fold|check|continue)'
        return {'adapter_version': self.instance['adapter_version'],
                'capabilities': Capabilities(images=False, action_mode='text').to_dict(),
                'action_schema': {'type': 'string', 'pattern': pattern, 'max_length': 256},
                'goal': 'Complete all scheduled hands and maximize native match score.',
                'hands': self.instance['hands'], 'controlled_role': self.instance['controlled_role']}

    def observe(self):
        observation = self.child.observe()
        if self.child.ended and not self.success():
            observation['legal_actions'] = ['continue']
        return {'hand_index': min(self.completed+1, self.instance['hands']),
                'hands_completed': self.completed, 'total_hands': self.instance['hands'],
                'last_result': copy.deepcopy(self.last_result), 'game': observation}

    def validate_action(self, action):
        if self.completed >= self.instance['hands']:
            raise ValueError('match closed')
        if self.child.ended:
            if action != 'continue':
                raise ValueError('acknowledge the already finished native hand with continue')
            return
        self.child.validate_action(action)

    def step(self, action):
        self.validate_action(action)
        if not self.child.ended:
            self.child.step(action)
        self.decisions += 1
        reward = 0.0
        if self.child.ended:
            payoff = self.child.total_return
            win = payoff > 0
            score = float(win) if self.instance['env_id'] == 'doudizhu' else payoff
            self.completed += 1
            self.wins += int(win)
            self.total_return += payoff
            self.scores.append(score)
            steps = (len(self.child.env.card_play_action_seq) if self.instance['env_id'] == 'doudizhu'
                     else self.child.env.timestep)
            self.native_steps += steps
            self.last_result = {'hand': self.completed, 'native_payoff': payoff,
                                'native_score': score, 'won': win, 'native_steps': steps}
            if self.instance['env_id'] not in {'uno', 'doudizhu'}:
                self.last_result.update(native_payoffs=copy.deepcopy(self.child.payoffs),
                                        controlled_player=self.child.seat)
            self.hand_results.append(copy.deepcopy(self.last_result))
            reward = payoff
            if self.completed < self.instance['hands']:
                self.child.close()
                self.child = self._new_hand()
        return Transition(reward, terminated=self.success())

    def success(self):
        return self.completed == self.instance['hands']

    def metrics(self):
        return {'match_complete': self.success(), 'hands_required': self.instance['hands'],
                'hands_completed': self.completed, 'wins': self.wins,
                'game': self.instance['env_id'], 'role': self.instance['controlled_role'],
                'native_score': sum(self.scores)/len(self.scores) if self.success() else 0.0,
                'native_return': self.total_return, 'controlled_decisions': self.decisions,
                'completed_native_steps': self.native_steps, 'hand_results': copy.deepcopy(self.hand_results)}

    def fingerprint(self):
        return state_hash({'child': self.child.fingerprint(), 'completed': self.completed,
                           'decisions': self.decisions, 'results': self.hand_results})

    def frame(self):
        return _renderer.render(self.instance['env_id'], self.observe(), step=self.decisions)

    def close(self):
        self.child.close()
