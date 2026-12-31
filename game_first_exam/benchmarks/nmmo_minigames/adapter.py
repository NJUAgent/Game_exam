"""Native 2.1 game classes; one controller for one team (one seat in a race)."""
import copy
import importlib.metadata
import json
import tempfile

import nmmo
import numpy as np
from PIL import Image, ImageDraw
from scripted.baselines import Melee, Random
from nmmo.core.game_api import TeamBattle, ProtectTheKing
from nmmo.minigames.center_race import RacetoCenter
from nmmo.minigames.king_hill import KingoftheHill
from nmmo.minigames.sandwich import Sandwich
from nmmo.core.tile import Tile
from nmmo.entity.entity import Entity
from nmmo.systems.item import Item
from contracts import Capabilities, Transition
from encoding import state_hash

GAMES = {'team-battle': TeamBattle, 'protect-the-king': ProtectTheKing,
         'race-to-center': RacetoCenter, 'king-of-the-hill': KingoftheHill, 'sandwich': Sandwich}


def public(value):
    if isinstance(value, dict):
        return {str(k): public(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [public(v) for v in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


def make_config(path, family):
    class World(nmmo.config.Medium, nmmo.config.AllGameSystems):
        pass
    config = World()
    controlled = list(range(1, 2 if family == 'race-to-center' else 9))
    # Upstream Melee unconditionally forages when resource observations are zero.
    # Sandwich disables resources; use the unmodified upstream random policy.
    opponent = Random if family == 'sandwich' else Melee
    for key, value in {'PLAYER_N': 64, 'NPC_N': 64, 'HORIZON': 1024,
                       'MAP_CENTER': 80, 'MAP_SIZE': 112, 'MAP_N': 1,
                       'PLAYERS': [nmmo.Agent if i in controlled else opponent for i in range(1, 65)],
                       'TEAMS': {i+1: list(range(i*8+1, i*8+9)) for i in range(8)},
                       'PATH_CWD': str(path), 'PATH_MAPS': 'maps',
                       'MAP_FORCE_GENERATION': True, 'MAP_GENERATE_PREVIEWS': False}.items():
        config.set(key, value)
    return config


def make_game(env, family):
    game = GAMES[family](env)
    if hasattr(game, 'adaptive_difficulty'):
        game.adaptive_difficulty = False
    # Keep each native game's initial difficulty and rules unchanged.
    return game


class Adapter:
    def __init__(self, instance, assets=None):
        for package, version in instance['engine_versions'].items():
            if importlib.metadata.version(package) != version:
                raise ValueError('engine version mismatch: ' + package)
        self.instance = copy.deepcopy(instance)
        self.controlled = list(range(1, 2 if instance['family'] == 'race-to-center' else 9))
        self.storage = tempfile.TemporaryDirectory(prefix='nmmo-minigames-')
        try:
            self.env = nmmo.Env(make_config(self.storage.name, instance['family']), seed=instance['seed'])
            self.game = make_game(self.env, instance['family'])
            self.state, _ = self.env.reset(map_id=1, game=self.game)
        except BaseException:
            self.storage.cleanup()
            raise
        self.decisions = 0
        self.total_return = 0.0
        self.reward_history = []
        self.ended = self.terminated = self.truncated = False
        self.action_sizes = {name: {arg: int(space.n) for arg, space in args.spaces.items()}
                             for name, args in self.env.action_space(1).spaces.items()}

    def spec(self):
        return public({'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'pattern': r'\{.*\}', 'max_length': 4096},
                'actions': copy.deepcopy(self.action_sizes), 'controlled_player_ids': self.controlled,
                'teams': public(self.env.config.TEAMS), 'goal': self.instance['family'],
                'horizon': self.env.config.HORIZON,
                'world': {'map_size': self.env.config.MAP_SIZE,
                          'playable_center_size': self.env.config.MAP_CENTER,
                          'center_tile': [self.env.config.MAP_SIZE//2]*2,
                          'seize_duration': getattr(self.game, 'seize_duration', None),
                          'minimum_survival': getattr(self.game, 'survival_crit', None)},
                'columns': {name: dict(cls.State.attr_name_to_col) for name, cls in
                            [('Tile', Tile), ('Entity', Entity), ('Inventory', Item), ('Market', Item)]},
                'action_format': 'JSON object mapping controlled player ID strings to native action dictionaries'})

    def observe(self):
        return {'controlled_player_ids': self.controlled,
                'players': {str(i): {'native': public(self.state[i]),
                                    'task': public(self.env.agent_task_map[i][0].progress_info)}
                            for i in self.controlled if i in self.env.realm.players and i in self.state},
                'alive_player_ids': [i for i in self.controlled if i in self.env.realm.players],
                'game_over': bool(self.game.is_over), 'native_return': self.total_return}

    def _parse(self, action):
        if self.ended or not isinstance(action, str) or len(action) > 4096:
            raise ValueError('ended episode or invalid action string')
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('duplicate key')
                result[key] = value
            return result
        try:
            value = json.loads(action, object_pairs_hook=unique)
        except (ValueError, RecursionError) as exc:
            raise ValueError('invalid JSON') from exc
        alive = {str(i) for i in self.controlled if i in self.env.realm.players}
        if not isinstance(value, dict) or value.keys() - alive:
            raise ValueError('action targets an uncontrolled or dead player')
        for actions in value.values():
            if not isinstance(actions, dict) or actions.keys() - self.action_sizes.keys():
                raise ValueError('unknown native action')
            for name, args in actions.items():
                sizes = self.action_sizes[name]
                if not isinstance(args, dict) or args.keys() != sizes.keys() or any(
                        type(v) is not int or not 0 <= v < sizes[k] for k, v in args.items()):
                    raise ValueError('invalid native argument')
        return {int(k): v for k, v in value.items()}

    def validate_action(self, action):
        self._parse(action)

    def step(self, action):
        self.state, rewards, _, _, _ = self.env.step(self._parse(action))
        # Mean over the original controlled roster, not the changing survivor count.
        reward = sum(float(rewards.get(i, 0)) for i in self.controlled) / len(self.controlled)
        self.reward_history.append(reward)
        self.total_return += reward
        self.decisions += 1
        alive = any(i in self.env.realm.players for i in self.controlled)
        self.ended = bool(self.game.is_over or not alive)
        self.truncated = self.ended and self.decisions >= self.env.config.HORIZON and not self.game.winners and alive
        self.terminated = self.ended and not self.truncated
        return Transition(reward, terminated=self.terminated, truncated=self.truncated)

    def success(self):
        return bool(set(self.game.winners or []) & set(self.controlled))

    def metrics(self):
        return {'success': int(self.success()), 'task_score': float(self.success()),
                'native_return': self.total_return, 'native_tick': int(self.env.realm.tick),
                'native_game_over': bool(self.game.is_over), 'winners': list(self.game.winners or []),
                'native_winning_score': float(self.game.winning_score),
                'controlled_player_ids': list(self.controlled),
                'alive_player_ids': [i for i in self.controlled if i in self.env.realm.players],
                'reward_history': list(self.reward_history)}

    def fingerprint(self):
        return state_hash({'tables': {n: t._data for n, t in self.env.realm.datastore._tables.items()},
                           'rng': self.env._np_random.bit_generator.state,
                           'rng_direction_index': self.env._np_random._dir_idx,
                           'rng_direction_sequence': self.env._np_random._dir_seq,
                           'tick': self.env.realm.tick,
                           'observation': self.observe(), 'metrics': self.metrics(), 'seed': self.instance['seed']})

    def frame(self):
        # Post-run audit only: never added to the model observation.
        size = self.env.config.MAP_SIZE
        image = Image.new('RGB', (560, 600), '#20242b')
        palette = np.array([[17,17,17],[36,105,172],[103,168,79],[38,109,53],
                            [137,137,137],[178,151,102],[186,120,85],[211,211,211],
                            [66,165,179],[140,95,194],[226,177,60],[221,102,136],
                            [90,130,100],[190,150,100],[70,130,180],[30,90,140]], dtype=np.uint8)
        tiles = Tile.Query.get_map(self.env.realm.datastore, size)
        materials = tiles[:, :, Tile.State.attr_name_to_col['material_id']]
        terrain = Image.fromarray(palette[materials % len(palette)])
        image.paste(terrain.resize((560,560),Image.Resampling.NEAREST),(0,0))
        draw = ImageDraw.Draw(image)
        for player in self.env.realm.players.values():
            r, c = player.pos
            x, y = c*560/size, r*560/size
            draw.ellipse((x-2, y-2, x+2, y+2), fill='yellow' if player.ent_id in self.controlled else 'cyan')
        for npc in self.env.realm.npcs.values():
            r, c = npc.pos
            x, y = c*560/size, r*560/size
            draw.rectangle((x-1, y-1, x+1, y+1), fill='orange')
        draw.text((8, 570), f"{self.instance['family']} | tick {self.decisions} | win {int(self.success())}", fill='white')
        return np.asarray(image, dtype=np.uint8)

    def close(self):
        self.env.close()
        self.storage.cleanup()
