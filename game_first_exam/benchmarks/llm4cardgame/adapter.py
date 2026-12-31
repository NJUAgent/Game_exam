"""Native RLCard rules, server-side opponents, and player-only observations."""
import copy
from enum import Enum
import importlib.metadata
import json
import textwrap

import numpy as np
import rlcard
from PIL import Image, ImageDraw

from contracts import Capabilities, Transition
from encoding import state_hash


def public_value(value):
    """Serialize only an already-whitelisted player field; never inspect objects."""
    if isinstance(value, Enum):
        return value.name
    if isinstance(value, np.generic):
        return value.item()
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [public_value(item) for item in value]
    raise TypeError('unsupported public card field')


def audit_value(value, active=None):
    """Canonical internal state, including deck and RNG; NEVER sent to the client."""
    active = set() if active is None else active
    if id(value) in active:
        return {'cycle': type(value).__name__}
    def nested(item):
        return audit_value(item, active | {id(value)})
    if isinstance(value, Enum):
        return {'enum': type(value).__name__, 'name': value.name}
    if isinstance(value, np.random.RandomState):
        return nested(value.get_state())
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): nested(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [nested(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted([nested(v) for v in value], key=lambda x: json.dumps(x, sort_keys=True))
    if callable(value):
        return {'callable': value.__module__ + '.' + value.__qualname__}
    if hasattr(value, '__dict__'):
        return {'class': type(value).__name__, 'fields': nested(vars(value))}
    raise TypeError('unsupported audit state: ' + type(value).__name__)


class Adapter:
    def __init__(self, instance, assets=None, *, allow_initial_terminal=False):
        for package, version in instance['engine_versions'].items():
            if importlib.metadata.version(package) != version:
                raise ValueError('card engine version mismatch: ' + package)
        self.instance = instance
        self.seat = instance['controlled_player']
        opponent_seed = instance['opponent_seed']
        if opponent_seed >= 2**32:
            opponent_seed = [opponent_seed & 0xffffffff, opponent_seed >> 32]
        self.opponent_rng = np.random.RandomState(opponent_seed)
        self.env = rlcard.make(instance['env_id'], config={'seed': instance['seed'], 'allow_step_back': False})
        self.state, self.player = self.env.reset()
        self.decisions = 0
        self.history = []
        self.total_return = 0.0
        self.ended = False
        self.payoffs = None
        self._advance_opponents()
        if self.env.is_over():
            if not allow_initial_terminal:
                raise ValueError('frozen deal ended before controlled player acted')
            # An opponent may fold before our first decision. Count this native
            # outcome rather than rejecting or redealing a legitimate hand.
            self.ended = True
            self.payoffs = [float(v) for v in self.env.get_payoffs()]
            self.total_return = self.payoffs[self.seat]
            self.last_observation = {'player_id': self.seat, 'legal_actions': [],
                                     'state': {}, 'action_history': copy.deepcopy(self.history),
                                     'terminal_payoff': self.total_return}

    def _action(self, index):
        name = self.instance['env_id']
        if name == 'uno':
            from rlcard.games.uno.utils import ACTION_LIST
            return ACTION_LIST[index]
        if name == 'gin-rummy':
            return str(index)
        if name == 'no-limit-holdem':
            return self.env.actions(index).name
        return self.env.actions[index]

    def _legal(self):
        if self.env.is_over():
            return {}
        return {self._action(int(i)): int(i) for i in self.state['legal_actions']}

    def validate_action(self, action):
        """Read-only pre-execution validation for the shared service boundary."""
        if self.ended or self.player != self.seat or action not in self._legal():
            raise ValueError('action is not legal in the current observation')

    def _native_step(self, index):
        self.history.append([int(self.player), self._action(index)])
        self.state, self.player = self.env.step(index)

    def _advance_opponents(self):
        # Advance only as a consequence of initialization or a submitted player action.
        # Keep an unexpected engine loop bounded; an overflow is an environment fault.
        for _ in range(4096):
            if self.env.is_over() or self.player == self.seat:
                return
            ids = list(self.state['legal_actions'])
            self._native_step(int(ids[self.opponent_rng.randint(len(ids))]))
        raise RuntimeError('opponent rollout exceeded safety bound')

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='enum').to_dict(),
                'action_schema': {'type': 'string', 'enum': [self._action(i) for i in range(self.env.num_actions)]},
                'observation': 'Controlled player information only; choose from observation.legal_actions.',
                'goal': 'Finish one native hand with positive payoff against a uniform-legal opponent.'}

    def observe(self):
        # Do NOT query get_state(seat) after termination: GinRummy _extract_state uses
        # the current actor, not the requested player. Retain the last safe snapshot.
        if self.ended:
            result = copy.deepcopy(self.last_observation)
            result.update(legal_actions=[], action_history=copy.deepcopy(self.history),
                          terminal_payoff=self.total_return)
            return result
        if self.player != self.seat:
            raise RuntimeError('observation requested on opponent turn')
        raw = self.state['raw_obs']
        name = self.instance['env_id']
        if name == 'gin-rummy':
            visible = {'card_planes': self.state['obs'].tolist()}
        else:
            fields = {'hand', 'all_chips', 'my_chips', 'public_card', 'public_cards',
                      'raise_nums', 'stakes', 'pot', 'stage', 'target', 'played_cards',
                      'num_cards', 'num_players', 'current_player'}
            visible = {key: public_value(value)
                       for key, value in raw.items() if key in fields}
        result = {'player_id': self.seat, 'legal_actions': list(self._legal()),
                  'state': visible, 'action_history': copy.deepcopy(self.history),
                  'terminal_payoff': None}
        self.last_observation = copy.deepcopy(result)
        return result

    def step(self, action):
        self.validate_action(action)
        # Preserve a player-only snapshot even when the opponent ends the hand.
        self.observe()
        self._native_step(self._legal()[action])
        self.decisions += 1
        self._advance_opponents()
        self.ended = bool(self.env.is_over())
        if self.ended:
            self.payoffs = [float(v) for v in self.env.get_payoffs()]
            self.total_return = self.payoffs[self.seat]
        return Transition(self.total_return if self.ended else 0.0, terminated=self.ended)

    def success(self):
        return self.ended and self.total_return > 0

    def metrics(self):
        return {'success': int(self.success()), 'win_score': int(self.success()),
                'native_return': self.total_return, 'native_payoffs': self.payoffs,
                'native_steps': self.env.timestep, 'controlled_decisions': self.decisions,
                'native_over': self.ended, 'controlled_player': self.seat}

    def fingerprint(self):
        return state_hash({'game': audit_value(self.env.game), 'rng': audit_value(self.env.np_random),
                           'opponent_rng': audit_value(self.opponent_rng), 'history': self.history,
                           'timestep': self.env.timestep, 'decisions': self.decisions, 'payoffs': self.payoffs})

    def frame(self):
        # Audit transcript, not an additional model observation or a native renderer.
        content = json.dumps(self.observe(), sort_keys=True)
        lines = textwrap.wrap(content, width=110)[:43]
        image = Image.new('RGB', (960, 640), 'white')
        ImageDraw.Draw(image).multiline_text((12, 12), '\n'.join(lines), fill='black', spacing=3)
        return np.asarray(image, dtype=np.uint8)

    def close(self):
        pass
