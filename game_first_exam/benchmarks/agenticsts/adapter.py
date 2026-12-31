"""Conservative HTTP bridge to one isolated, already initialized native STS2 run.

No game rules, resets, model gateway, trajectory replay or native asset launcher
live here. The owner must verify and isolate the actual game process first.
"""
import copy
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from contracts import Capabilities, Transition
from pathlib import Path
from sts_context import FrozenContext


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate JSON field')
        result[key] = value
    return result


def _constant(value):
    raise ValueError('nonfinite JSON value')


def _json(text):
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant)


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def run_identity(value):
    return hashlib.sha256(value.encode()).hexdigest()


def _changed_paths(left, right, prefix=''):
    if type(left) is not type(right):
        return [prefix]
    if isinstance(left, dict):
        result = []
        for key in sorted(left.keys() | right.keys()):
            result.extend(_changed_paths(left.get(key), right.get(key), prefix + '.' + key))
        return result
    if isinstance(left, list):
        if len(left) != len(right): return [prefix + '.length']
        return [p for i, (a, b) in enumerate(zip(left, right)) for p in _changed_paths(a, b, prefix + '.' + str(i))]
    return [] if left == right else [prefix]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError('native API redirects are forbidden')


class NativeClient:
    """Fixed loopback routes; a possibly executed POST is never retried."""
    def __init__(self, endpoint, timeout=30):
        parsed = urllib.parse.urlsplit(endpoint)
        if (parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1', 'localhost', '::1'}
                or parsed.username is not None or parsed.password is not None
                or parsed.path not in {'', '/'} or parsed.query or parsed.fragment
                or parsed.port is None):
            raise ValueError('native game API must be a fixed loopback HTTP endpoint with a port')
        self.endpoint = endpoint.rstrip('/')
        self.timeout = timeout
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    def request(self, route, body=None):
        if route not in {'/health', '/state', '/action'} or (route == '/action') != (body is not None):
            raise ValueError('unsupported native route/method')
        encoded = None if body is None else json.dumps(body, allow_nan=False).encode()
        request = urllib.request.Request(self.endpoint + route, data=encoded,
                                         headers={'Accept': 'application/json', 'Content-Type': 'application/json'})
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise RuntimeError('native API response exceeds the bridge limit')
            result = _json(raw.decode('utf-8'))
        except (OSError, UnicodeError, ValueError) as exc:
            raise RuntimeError('native API request failed; outcome is not assumed or retried') from exc
        if (not isinstance(result, dict) or result.get('ok') is not True
                or not isinstance(result.get('request_id'), str) or not result['request_id']
                or not isinstance(result.get('data'), dict)):
            raise RuntimeError('native API returned an error or malformed envelope')
        return result['data']


NO_ARGUMENT = frozenset({'end_turn', 'confirm_selection', 'cancel_selection', 'close_cards_view',
    'close_capstone_overlay', 'close_pause_menu', 'skip_reward_cards', 'sacrifice_reward_cards',
    'collect_rewards_and_proceed', 'proceed', 'confirm_modal', 'dismiss_modal', 'open_shop_inventory', 'close_shop_inventory',
    'remove_card_at_shop', 'open_chest', 'crystal_sphere_proceed'})
INDEX_PATHS = {
    'select_deck_card': ('selection', 'selectable_cards'),
    'claim_reward': ('reward', 'rewards'),
    'choose_reward_card': ('reward', 'card_options'),
    'choose_reward_alternative': ('reward', 'alternatives'),
    'choose_map_node': ('map', 'available_nodes'),
    'choose_event_option': ('event', 'options'),
    'choose_rest_option': ('rest', 'options'),
    'buy_card': ('shop', 'cards'), 'buy_relic': ('shop', 'relics'), 'buy_potion': ('shop', 'potions'),
    'choose_treasure_relic': ('chest', 'relic_options'),
    'discard_potion': ('run', 'potions'), 'use_potion': ('run', 'potions'),
    'play_card': ('combat', 'hand'),
}
SUPPORTED = NO_ARGUMENT | INDEX_PATHS.keys() | {'resolve_rewards', 'crystal_sphere_set_tool', 'crystal_sphere_click_cell'}
PUBLIC_FIELDS = frozenset({'state_version', 'screen', 'in_combat', 'turn', 'combat_type', 'boss_stage',
    'is_final_boss', 'act', 'combat', 'run', 'map', 'selection', 'cards_view', 'chest', 'event',
    'crystal_sphere', 'shop', 'rest', 'reward', 'bundles', 'modal', 'game_over'})


class Adapter:
    def __init__(self, instance, assets=None, *, endpoint=None):
        self.instance = copy.deepcopy(instance)
        self.client = NativeClient(endpoint or os.environ.get('STS2_API_URL', 'http://127.0.0.1:8128'))
        self.closed = self.faulted = False
        self.decisions = 0
        self.context = FrozenContext(instance["experiment_condition"], assets or Path(__file__).parent, instance["context_sha256"])
        health = self.client.request('/health')
        if (health.get('service') != 'sts2-ai-agent' or health.get('status') != 'ready'
                or any(health.get(key) != instance[key] for key in ('game_version', 'mod_version'))
                or health.get('protocol_version') != instance['native_protocol']):
            raise RuntimeError('native game/mod versions or health do not match the trusted instance')
        self.state = self.client.request('/state')
        self._check_state(self.state)
        if self.state.get('game_over') is not None:
            raise RuntimeError('native run must begin before termination')

    def _check_state(self, state):
        if not isinstance(state, dict) or state.get('state_version') != self.instance['state_version']:
            raise RuntimeError('unsupported native state')
        identifier = state.get('run_id')
        if (not isinstance(identifier, str) or identifier == 'run_unknown'
                or run_identity(identifier) != self.instance['native_run_id_sha256']):
            raise RuntimeError('native run identity changed or is unavailable')
        if state.get('session') != {'mode': 'singleplayer', 'phase': 'run', 'control_scope': 'local_player'}:
            raise RuntimeError('native session left its isolated single-player run')
        run = state.get('run')
        if (not isinstance(run, dict) or not isinstance(run.get('character_id'), str)
                or run['character_id'].upper() != self.instance['character']
                or type(run.get('ascension')) is not int or run['ascension'] != self.instance['ascension']
                or type(run.get('floor')) is not int or run['floor'] < 0):
            raise RuntimeError('native run character, ascension or floor is unavailable/inconsistent')
        actions = state.get('available_actions')
        if (not isinstance(actions, list) or any(not isinstance(action, str) for action in actions)
                or len(actions) != len(set(actions))):
            raise RuntimeError('native action names are malformed')
        if not isinstance(state.get('screen'), str):
            raise RuntimeError('native screen is unavailable')
        terminal = state.get('game_over')
        if terminal is not None:
            if (state['screen'] != 'GAME_OVER' or not isinstance(terminal, dict)
                    or type(terminal.get('is_victory')) is not bool
                    or type(terminal.get('floor')) is not int or terminal['floor'] != run['floor']
                    or not isinstance(terminal.get('character_id'), str)
                    or terminal['character_id'].upper() != self.instance['character']):
                raise RuntimeError('native GameOver verdict lacks matching outcome/floor/character')
        elif state['screen'] == 'GAME_OVER' or not set(actions) & SUPPORTED:
            raise RuntimeError('native screen is not a supported decision point')
        json.dumps(state, allow_nan=False)

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text').to_dict(),
                'action_schema': {'type': 'string', 'pattern': r'\{[\s\S]*\}', 'max_length': 4096},
                'observation': 'Structured native gameplay state; available_actions is filtered to gameplay commands.',
                'goal': 'Win the current single-player Silent/A0 run. No reset or new run is available.'}

    def observe(self):
        result = {key: copy.deepcopy(value) for key, value in self.state.items() if key in PUBLIC_FIELDS}
        result['available_actions'] = [] if self.ended else [v for v in self.state['available_actions'] if v in SUPPORTED]
        # Native structured payload lists the actual pile order. Publish only its
        # unordered contents, as an ordinary player can inspect the draw pile.
        combat = result.get('combat')
        if isinstance(combat, dict) and isinstance(combat.get('player'), dict):
            pile = combat['player'].get('draw_cards')
            if isinstance(pile, list):
                # Position indices would reveal the original draw order even after sorting.
                cards = [{k: v for k, v in item.items() if k != 'index'} for item in pile]
                combat['player']['draw_cards'] = sorted(cards, key=lambda item: json.dumps(item, sort_keys=True))
        chest = result.get('chest')
        if isinstance(chest, dict):
            # Upstream labels proceed-button readiness as 'claimed', even before picking.
            chest.pop('has_relic_been_claimed', None)
        context = getattr(self, "context", None)
        if context is not None:
            provided = context.retrieve(self.state)
            if provided is not None: result["reference_context"] = provided
        return result

    @property
    def ended(self):
        return self.state.get('game_over') is not None

    def _option(self, path, index):
        parent = self.state.get(path[0])
        options = parent.get(path[1]) if isinstance(parent, dict) else None
        if not isinstance(options, list):
            raise ValueError('indexed choices are unavailable in the current snapshot')
        matches = [item for item in options if isinstance(item, dict)
                   and type(item.get('index')) is int and item['index'] == index]
        if len(matches) != 1:
            raise ValueError('index is not a current native option')
        return matches[0]

    def _action(self, action):
        if self.closed or self.faulted:
            raise RuntimeError('native bridge is closed or faulted')
        if self.ended:
            raise ValueError('native run is over')
        if not isinstance(action, str) or not 1 <= len(action) <= 4096:
            raise ValueError('action must be a JSON string')
        try:
            body = _json(action)
        except (ValueError, TypeError) as exc:
            raise ValueError('invalid action JSON') from exc
        if not isinstance(body, dict) or not isinstance(body.get('action'), str):
            raise ValueError('action must be an object with a command name')
        name = body['action']
        if name not in SUPPORTED or name not in self.state['available_actions']:
            raise ValueError('command is not available for this decision')
        required, optional = set(), set()
        if name in INDEX_PATHS:
            required = {'card_index' if name == 'play_card' else 'option_index'}
            optional = {'target_index'} if name in {'play_card', 'use_potion'} else set()
        elif name == 'resolve_rewards':
            optional = {'option_index'}
        elif name == 'crystal_sphere_set_tool':
            required = {'tool'}
        elif name == 'crystal_sphere_click_cell':
            required = {'x', 'y'}
        if not required <= body.keys() or body.keys() - {'action'} - required - optional:
            raise ValueError('unknown or missing action parameter')
        for key, value in body.items():
            if key in {'action', 'tool'}:
                continue
            lower = -1 if name == 'resolve_rewards' and key == 'option_index' else 0
            if type(value) is not int or not lower <= value < 2**31:
                raise ValueError('indices must be native nonnegative integers (-1 may skip reward cards)')
        if name in INDEX_PATHS:
            index = body['card_index' if name == 'play_card' else 'option_index']
            option = self._option(INDEX_PATHS[name], index)
            if any(option.get(key) is False for key in ('is_enabled', 'is_selectable', 'enough_gold', 'is_stocked', 'claimable')) or option.get('is_locked') is True:
                raise ValueError('the selected option is disabled')
            if name == 'play_card' and option.get('playable') is not True:
                raise ValueError('the selected card is not playable')
            if name in {'play_card', 'use_potion'}:
                if name == 'use_potion' and (option.get('occupied') is not True or option.get('can_use') is not True):
                    raise ValueError('the selected potion cannot be used')
                if option.get('requires_target') is True and 'target_index' not in body:
                    raise ValueError('the selected action requires a target')
                if 'target_index' in body:
                    targets = option.get('valid_target_indices')
                    if not isinstance(targets, list) or body['target_index'] not in targets:
                        raise ValueError('target is not legal for this action')
            if name == 'discard_potion' and (option.get('occupied') is not True or option.get('can_discard') is not True):
                raise ValueError('the selected potion slot is empty')
        if name in {'confirm_modal', 'dismiss_modal'}:
            modal = self.state.get('modal')
            flag = 'can_confirm' if name == 'confirm_modal' else 'can_dismiss'
            if not isinstance(modal, dict) or modal.get(flag) is not True:
                raise ValueError('modal command is not currently enabled')
        if name == 'resolve_rewards' and body.get('option_index', -1) >= 0:
            self._option(('reward', 'card_options'), body['option_index'])
        if name.startswith('crystal_sphere_'):
            sphere = self.state.get('crystal_sphere')
            if not isinstance(sphere, dict):
                raise ValueError('Crystal Sphere is unavailable')
            if name == 'crystal_sphere_set_tool':
                tool = body['tool']
                if tool not in {'big', 'small'} or sphere.get('can_use_' + tool + '_tool') is not True:
                    raise ValueError('tool is not available')
            elif name == 'crystal_sphere_click_cell':
                cells = sphere.get('clickable_cells')
                if not isinstance(cells, list) or {'x': body['x'], 'y': body['y']} not in cells:
                    raise ValueError('cell is not clickable')
        return body

    def validate_action(self, action):
        self._action(action)

    def step(self, action):
        body = self._action(action)
        try:
            current = self.client.request('/state')
            if _hash(current) != _hash(self.state):
                raise RuntimeError('native state changed outside the submitted action; fields=' + ','.join(_changed_paths(self.state, current)[:16]))
            response = self.client.request('/action', body)
            if (response.get('action') != body['action'] or response.get('status') not in {'completed', 'pending'}
                    or type(response.get('stable')) is not bool):
                raise RuntimeError('native action returned an invalid acknowledgement')
            # The mod acknowledges end_turn before enemy animations finish.
            # Poll reads only: never replay an ambiguously executed POST.
            state = self._settle(response.get('state'), body['action'])
            self._check_state(state)
            if state['run']['floor'] < self.state['run']['floor']:
                raise RuntimeError('native floor moved backwards')
            self.state = copy.deepcopy(state)
            self.decisions += 1
        except Exception:
            self.faulted = True
            raise
        # The native API has no RL reward. Victory is scored separately.
        return Transition(0.0, terminated=self.ended)

    def _settle(self, state, action=None):
        deadline = time.monotonic() + 120
        previous = None
        while time.monotonic() < deadline:
            if not isinstance(state, dict):
                raise RuntimeError('native transition has no state')
            identifier = state.get('run_id')
            if not isinstance(identifier, str) or run_identity(identifier) != self.instance['native_run_id_sha256']:
                raise RuntimeError('native run identity changed during transition')
            actionable = state.get('game_over') is not None or bool(set(state.get('available_actions', [])) & SUPPORTED)
            # In v0.111.1 the relic collection appears before its proceed button.
            # The latter enables about two seconds later and changes the payload.
            # Wait for that native UI completion only for opening a chest.
            if action == 'open_chest' and state.get('screen') == 'CHEST':
                actionable = actionable and 'proceed' in state.get('available_actions', [])
            sphere = state.get('crystal_sphere')
            if isinstance(sphere, dict) and sphere.get('is_finished') is True:
                # Completion is set before the final button animation finishes.
                actionable = actionable and sphere.get('can_proceed') is True
            checksum = _hash(state)
            if actionable and checksum == previous:
                return state
            previous = checksum if actionable else None
            time.sleep(0.15)
            state = self.client.request('/state')
        raise RuntimeError('native transition did not reach a stable decision within 120 seconds')

    def success(self):
        return bool(self.ended and self.state['game_over']['is_victory'])

    def metrics(self):
        if self.faulted:
            raise RuntimeError('a native API fault cannot supply metrics')
        floor = self.state['run']['floor']
        bosses = 0 if floor < 18 else 1 if floor < 34 else 2
        score = (100.0 if self.success() else floor + (52 / 3) * bosses) if self.ended else None
        return {'success': int(self.success()), 'win_score': int(self.success()),
                'native_over': self.ended, 'native_victory': self.success(),
                'floor': floor, 'paper_score': score, 'native_return': 0.0,
                'controlled_decisions': self.decisions,
                'character': self.instance['character'], 'ascension': self.instance['ascension'],
                'native_run_id_sha256': self.instance['native_run_id_sha256'],
                'experiment_condition': self.instance['experiment_condition']}

    def fingerprint(self):
        # A snapshot checksum, not a complete native engine/RNG checkpoint.
        return _hash(self.state)

    def frame(self):
        return None

    def close(self):
        # The bridge neither quits nor reinitializes the externally owned game.
        self.closed = True
