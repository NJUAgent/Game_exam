"""PokeRL on PyBoy. Only the exam goals and multi-run schedule are local.

The pinned wrapper defines input timing, all eight observation channels and
incremental rewards. Only the separate verifier receives the score evidence.
"""
import base64
import hashlib
import importlib.metadata
import json
import os
import sys
import zlib
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

ACTIONS = ['noop', 'up', 'down', 'left', 'right', 'a', 'b']
ROM_SHA256 = '5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b'
ROM_SIZE = 1048576
STARTERS = {0x99: 'Bulbasaur', 0xB0: 'Charmander', 0xB1: 'Squirtle'}
STARTER_MASK = {'Bulbasaur': 1, 'Charmander': 2, 'Squirtle': 4}
MAP_OUTSIDE = 0
MAP_VIRIDIAN = 1
MAP_ROUTE1 = 12
MAP_LAB = 40
MAP_HOUSE = (37, 38)
ENGINE_COMMIT = '7a6710d2cc1214e6cd606a9fc984ce789de32d2e'


def verify_rom_assets(rom_path):
    """Fail closed unless the legally supplied ROM and frozen save state match the pinned profile."""
    path = Path(rom_path)
    if not path.is_file():
        raise ValueError('PokeRL ROM missing: supply a legally obtained Pokemon Red (USA, Europe) '
                         '(SGB Enhanced) ROM at ' + str(path))
    data = path.read_bytes()
    if len(data) != ROM_SIZE:
        raise ValueError('PokeRL ROM size mismatch (expected 1048576 bytes): ' + str(path))
    if hashlib.sha256(data).hexdigest() != ROM_SHA256:
        raise ValueError('PokeRL ROM SHA-256 mismatch (expected the pinned Pokemon Red USA/EU image): ' + str(path))
    state = Path(str(path).replace('.gb', '.gb.state'))
    if not state.is_file() or state.stat().st_size == 0:
        raise ValueError('PokeRL frozen save state missing or empty (generate it with PyBoy 2.6.1): ' + str(state))


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('pokerl dependency version mismatch: ' + name)
        directory = os.environ.get('POKERL_DIR', '/srv/pokerl')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        commit_file = Path(os.environ.get('POKERL_COMMIT_FILE', '/srv/pokerl_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != instance['engine_commit']:
            raise ValueError('pokerl source commit pin mismatch; start with the pinned simulator source')
        verify_rom_assets(instance['rom_path'])
        from pokemon_env import PokemonRedEnv, PokemonRedWrapper

        self.family = instance['family']
        self.runs = int(instance.get('runs') or 1)
        self.per_run_steps = int(instance['per_run_steps'])
        self.max_steps = int(instance['max_steps'])
        self._raw = PokemonRedEnv(rom_path=instance['rom_path'], render_mode='rgb_array',
                                  headless=True, training_mode=instance['training_mode'])
        self.env = PokemonRedWrapper(self._raw, stack_frames=instance['frame_stack'])
        obs, info = self.env.reset()
        self.obs = obs
        self.info = info
        self.steps = 0
        self.ended = False
        self.native_done = False
        self.terminated = False
        self.truncated = False
        self.total_reward = 0.0
        self.trace = hashlib.sha256()
        self.run_index = -1
        self.run_steps = 0
        self.run_results = []
        self.starters_mask = 0
        self.starter = None
        self.story_complete = False
        self.visited_outside = False
        self.visited_lab = False
        self.rival_battle_seen = False
        self.rival_battle_won = False
        self._in_rival_battle = False
        self.visited_route1 = False
        self.reached_viridian = False
        self.party_alive = False
        self.battle_seen = False
        self.battle_ended = False
        self.battle_hp_at_end = None
        self._setup_run(0, initial=True)

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Four native screen/mask pairs as compressed uint8 bytes plus the latest screen PNG.'}

    def _rgb(self):
        return np.repeat(self.obs[:, :, -2, None], 3, axis=2)

    def observe(self):
        if self.obs.shape != (72, 80, 8) or self.obs.dtype != np.uint8:
            raise RuntimeError("unexpected PokeRL frame stack")
        return {'image_png_base64': png(self._rgb()), 'image_height': 72, 'image_width': 80,
                'stack_uint8_zlib_base64': base64.b64encode(zlib.compress(self.obs.tobytes())).decode('ascii')}

    def _setup_run(self, index, initial=False):
        if not initial:
            obs, info = self.env.reset()
            self.obs, self.info = obs, info
        self.run_index = index
        self.run_steps = 0
        self.starter = None
        self.story_complete = False
        self.visited_outside = False
        self.visited_lab = False
        self.rival_battle_seen = False
        self.rival_battle_won = False
        self._in_rival_battle = False
        self.visited_route1 = False
        self.reached_viridian = False
        self.party_alive = False
        self.battle_seen = False
        self.battle_ended = False
        self.battle_hp_at_end = None
        self.battle_hp_bytes = None
        self.start_map_id = self.info.get('map_id')
        self._update_story()

    @staticmethod
    def _party_hp_bytes(memory, index):
        # Current HP is a big-endian word, unlike the upstream word helper.
        base = 0xD16C + 44 * index
        return bytes([memory.read_byte(base), memory.read_byte(base + 1)])

    @classmethod
    def _party_alive(cls, memory):
        return any(int.from_bytes(cls._party_hp_bytes(memory, index), 'big') > 0
                   for index in range(int(memory.get_party_count())))

    def _update_story(self):
        # A memory-reader error must invalidate the trial, not become a loss.
        memory = self._raw.memory
        map_id = int(self.info['map_id'])
        party = int(memory.get_party_count())
        in_battle = bool(self.info.get('in_battle', False))
        self.party_alive = self._party_alive(memory)
        if map_id == MAP_ROUTE1:
            self.visited_route1 = True
        if map_id == MAP_VIRIDIAN:
            self.reached_viridian = True
        if party >= 1 and not self.starter:
            species = int(memory.read_byte(0xD16B))
            # Party count can be raised several frames before the first
            # party-mon species byte is populated; re-read until valid.
            if species in STARTERS:
                self.starter = STARTERS[species]
        if map_id == MAP_OUTSIDE:
            self.visited_outside = True
        if map_id == MAP_LAB:
            self.visited_lab = True
        if in_battle:
            self.battle_seen = True
            if self.starter and int(memory.get_battle_type()) == 2:
                self.rival_battle_seen = True
                self._in_rival_battle = True
        elif self._in_rival_battle:
            self._in_rival_battle = False
            self.battle_ended = True
            raw_hp = self._party_hp_bytes(memory, 0)
            self.battle_hp_bytes = raw_hp.hex()
            self.battle_hp_at_end = int.from_bytes(raw_hp, 'big')
            if map_id not in MAP_HOUSE and self.battle_hp_at_end > 0:
                self.rival_battle_won = True
        self.story_complete = bool(self.starter in STARTER_MASK and self.visited_outside
                                   and self.visited_lab and self.rival_battle_won)

    def step(self, action):
        transition = self._advance(action)
        # Bind the ordered live transitions to the separately sealed verdict.
        row = [self.steps, action, transition.reward, self.fingerprint()]
        self.trace.update(json.dumps(row, allow_nan=False).encode())
        return transition

    def _advance(self, action):
        if self.ended:
            raise ValueError('episode closed')
        if action not in ACTIONS:
            raise ValueError('unknown PokeRL action: ' + str(action))
        obs, reward, terminated, truncated, info = self.env.step(ACTIONS.index(action))
        self.obs, self.info = obs, info
        self.steps += 1
        self.run_steps += 1
        reward = float(reward)
        self.total_reward += reward
        native_terminated = bool(terminated)
        native_truncated = bool(truncated)
        self._update_story()
        if self.family == 'house-exit':
            run_won = self.info.get('map_id') == MAP_OUTSIDE
        elif self.family == 'rival-battle':
            run_won = self.rival_battle_won
        elif self.family == 'reach-viridian':
            run_won = bool(self.start_map_id == MAP_OUTSIDE and self.visited_route1
                           and self.reached_viridian and self.party_alive
                           and self.info.get('map_id') == MAP_VIRIDIAN)
        else:
            run_won = self.story_complete
        blackout = self.family == 'reach-viridian' and not self.party_alive
        battle_end = self.family in ('rival-battle', 'story-run', 'starter-sweep') and self.battle_ended
        if (run_won or blackout or battle_end or native_terminated or native_truncated
                or self.run_steps >= self.per_run_steps):
            self.run_results.append({'won': int(run_won), 'starter': self.starter,
                                     'steps': self.run_steps})
            if self.starter in STARTER_MASK:
                self.starters_mask |= STARTER_MASK[self.starter]
            if self.run_index + 1 < self.runs:
                self._setup_run(self.run_index + 1)
                return Transition(reward)
            self.ended = True
            self.native_done = self.terminated = native_terminated
            self.truncated = native_truncated
            # A goal on the final step takes precedence over exhausting the cap.
            policy = not (native_terminated or native_truncated) and (
                run_won or blackout or battle_end or self.steps < self.max_steps)
            return Transition(reward, native_terminated, native_truncated, policy_stop=policy)
        return Transition(reward)

    def _objective_met(self):
        if self.family == 'house-exit':
            return bool(self.ended and self.info.get('map_id') == MAP_OUTSIDE)
        if self.family == 'rival-battle':
            return bool(self.rival_battle_won)
        if self.family == 'reach-viridian':
            return bool(self.ended and self.start_map_id == MAP_OUTSIDE
                        and self.reached_viridian and self.visited_route1 and self.party_alive
                        and self.info.get('map_id') == MAP_VIRIDIAN)
        if self.family == 'story-run':
            return bool(self.ended and self.story_complete and self.starter in STARTER_MASK)
        if self.family == 'starter-sweep':
            return bool(self.ended and len(self.run_results) == self.runs
                        and all(r['won'] for r in self.run_results)
                        and self.starters_mask == 7)
        return False

    def success(self):
        return self._objective_met()

    def metrics(self):
        success = int(self.success())
        info = self.info
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.instance['native_max_steps'],
                'native_return': self.total_reward,
                'map_id': info.get('map_id'), 'player_x': info.get('player_x'),
                'player_y': info.get('player_y'),
                'in_grass': bool(info.get('in_grass', False)),
                'in_battle': bool(info.get('in_battle', False)),
                'battle_seen': self.battle_seen, 'battle_hp_at_end': self.battle_hp_at_end,
                'battle_hp_bytes': self.battle_hp_bytes, 'trace_sha256': self.trace.hexdigest(),
                'start_map_id': self.start_map_id,
                'visited_route1': bool(self.visited_route1),
                'reached_viridian': bool(self.reached_viridian),
                'party_alive': bool(self.party_alive),
                'starter': self.starter,
                'story_complete': bool(self.story_complete),
                'visited_outside': bool(self.visited_outside),
                'visited_lab': bool(self.visited_lab),
                'rival_battle_seen': bool(self.rival_battle_seen),
                'rival_battle_won': bool(self.rival_battle_won),
                'completed_runs': list(self.run_results),
                'runs_played': len(self.run_results), 'runs_total': self.runs,
                'runs_complete': sum(r['won'] for r in self.run_results),
                'starters_mask': int(self.starters_mask),
                'per_run_steps': self.per_run_steps,
                'native_done': bool(self.native_done)}

    def fingerprint(self):
        info = self.info
        return state_hash({'adapter': 'pokerl', 'family': self.instance['family'],
                           'runs': self.runs, 'per_run_steps': self.per_run_steps,
                           'steps': self.steps, 'run': self.run_index,
                           'stack': hashlib.sha256(self.obs.tobytes()).hexdigest(),
                           'map_id': info.get('map_id'), 'player_x': info.get('player_x'),
                           'player_y': info.get('player_y'),
                           'in_battle': bool(info.get('in_battle', False)),
                           'in_grass': bool(info.get('in_grass', False)),
                           'episode_reward': round(float(info.get('episode_reward', 0.0)), 4)})

    def frame(self):
        return self._rgb()

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
