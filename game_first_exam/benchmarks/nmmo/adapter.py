"""Neural MMO 2.0: one native seat, native scripted population, native tasks."""
import copy
import importlib.metadata
import json
import tempfile

import nmmo
import numpy as np
from PIL import Image, ImageDraw
from scripted.baselines import Melee
from nmmo.core.tile import Tile
from nmmo.entity.entity import Entity
from nmmo.systems.item import Item
from nmmo.task import task_api, base_predicates

from contracts import Capabilities, Transition
from encoding import state_hash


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


def make_config(path):
    class SmallWorld(nmmo.config.Small, nmmo.config.AllGameSystems):
        pass
    config = SmallWorld()
    # A distinct policy for every seat avoids treating the whole population as
    # one team. Only seat 1 is controlled externally; all others are upstream Melee.
    config.set('PLAYERS', [nmmo.Agent] + [Melee] * 63)
    config.set('PATH_CWD', str(path))
    config.set('PATH_MAPS', 'maps')
    config.set('MAP_FORCE_GENERATION', True)
    config.set('MAP_GENERATE_PREVIEWS', False)
    return config


def tasks(instance, agents):
    if instance['family'] == 'survival':
        return task_api.nmmo_default_task(agents)
    return task_api.make_same_task(base_predicates.DistanceTraveled, agents,
                                  pred_kwargs={'dist': instance['target_distance']})


class Adapter:
    def __init__(self, instance, assets=None):
        for package, version in instance['engine_versions'].items():
            if importlib.metadata.version(package) != version:
                raise ValueError('Neural MMO engine version mismatch: ' + package)
        self.instance = copy.deepcopy(instance)
        self.seat = 1
        self.storage = tempfile.TemporaryDirectory(prefix='nmmo-')
        try:
            self.config = make_config(self.storage.name)
            self.env = nmmo.Env(self.config, seed=instance['seed'])
            self.state = self.env.reset(map_id=1, make_task_fn=lambda: tasks(instance, self.env.possible_agents))
        except BaseException:
            self.storage.cleanup()
            raise
        self.total_return = 0.0
        self.ended = False
        self.native_done = False
        self.decisions = 0
        self.reward_history = []
        self.task = self.env.agent_task_map[self.seat][0]
        self.action_sizes = {name: {arg: space.n for arg, space in args.spaces.items()}
                             for name, args in self.env.action_space(self.seat).spaces.items()}

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text').to_dict(),
                'action_schema': {'type': 'string', 'pattern': r'\{.*\}', 'max_length': 4096},
                'actions': copy.deepcopy(self.action_sizes),
                'columns': {name: dict(cls.State.attr_name_to_col)
                            for name, cls in [('Tile', Tile), ('Entity', Entity), ('Inventory', Item), ('Market', Item)]},
                'goal': self.instance['family'], 'horizon': self.config.HORIZON,
                'target_distance': self.instance['target_distance'],
                'observation': 'Native to_gym observation for seat 1; indices target observation rows.'}

    def observe(self):
        return {'player_id': self.seat, 'native': public(self.state[self.seat]),
                'task': public(self.task.progress_info), 'native_return': self.total_return,
                'alive': self.seat in self.env.realm.players}

    def _parse(self, action):
        if self.ended:
            raise ValueError('episode ended')
        if not isinstance(action, str) or len(action) > 4096:
            raise ValueError('action must be a JSON object string of at most 4096 characters')
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('duplicate action key')
                result[key] = value
            return result
        try:
            value = json.loads(action, object_pairs_hook=unique)
        except (ValueError, RecursionError) as exc:
            raise ValueError('invalid action JSON') from exc
        if not isinstance(value, dict) or value.keys() - self.action_sizes.keys():
            raise ValueError('unknown native action')
        for name, args in value.items():
            sizes = self.action_sizes[name]
            if not isinstance(args, dict) or args.keys() != sizes.keys():
                raise ValueError('native action requires exactly its declared arguments')
            if any(type(index) is not int or not 0 <= index < sizes[key] for key, index in args.items()):
                raise ValueError('native argument index out of range')
        # Do not replace native no-op/invalid-target semantics with a custom mask rule.
        return value

    def validate_action(self, action):
        self._parse(action)

    def step(self, action):
        value = self._parse(action)
        self.state, rewards, dones, _ = self.env.step({self.seat: value})
        reward = float(rewards[self.seat])
        self.reward_history.append(reward)
        self.total_return += reward
        self.decisions += 1
        self.native_done = bool(dones[self.seat])
        self.ended = self.native_done
        # 2.0 returns one done flag for death AND horizon, not Gymnasium truncation.
        return Transition(reward, terminated=self.native_done)

    def success(self):
        if self.instance['family'] == 'survival':
            return self.ended and self.seat in self.env.realm.players and self.decisions == self.config.HORIZON
        return bool(self.task.completed)

    def metrics(self):
        progress = float(self.task.progress_info['max_progress'])
        score = (max(0.0, self.total_return) / self.config.HORIZON
                 if self.instance['family'] == 'survival' else progress)
        return {'success': int(self.success()), 'task_score': score,
                'native_return': self.total_return, 'native_tick': int(self.env.realm.tick),
                'native_done': self.native_done, 'alive': self.seat in self.env.realm.players,
                'task_completed': bool(self.task.completed), 'max_progress': progress,
                'reward_history': list(self.reward_history)}

    def fingerprint(self):
        # Internal audit projection, never a player observation or a full checkpoint.
        tables = {name: table._data for name, table in self.env.realm.datastore._tables.items()}
        return state_hash({'tables': tables, 'rng': self.env._np_random.bit_generator.state,
                           'tick': self.env.realm.tick, 'observation': self.observe(),
                           'metrics': self.metrics(), 'seed': self.instance['seed']})

    def frame(self):
        # Audit-only local terrain visualization; native 3D renderer is external.
        obs = self.state[self.seat]
        image = Image.new('RGB', (480, 520), '#20242b')
        draw = ImageDraw.Draw(image)
        palette = ['#111111', '#2469ac', '#67a84f', '#266d35', '#898989', '#b29766',
                   '#ba7855', '#d3d3d3', '#42a5b3', '#8c5fc2', '#e2b13c', '#dd6688']
        columns = Tile.State.attr_name_to_col
        tiles = obs['Tile']
        if np.any(tiles):
            r0, c0 = int(tiles[0, columns['row']]), int(tiles[0, columns['col']])
            for tile in tiles:
                r, c, mat = (int(tile[columns[k]]) for k in ('row', 'col', 'material_id'))
                x, y = (c-c0)*32, (r-r0)*32
                draw.rectangle((x, y, x+31, y+31), fill=palette[mat % len(palette)])
        draw.text((8, 490), f"seat 1 | tick {self.decisions} | return {self.total_return:.3f}", fill='white')
        return np.asarray(image, dtype=np.uint8)

    def close(self):
        self.env.close()
        self.storage.cleanup()
