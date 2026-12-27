"""Thin PokeRL adapter: Pokemon Red on PyBoy with the PokeRL sequence environments.

Upstream: reddheeraj/PokemonRL at the pinned commit. The adapter wraps
PokemonRedEnv(training_mode=...) and PokemonRedWrapper: the agent sees the live
game screen as a PNG and submits one of the 7 native button actions. A legally
obtained Pokemon Red (USA, Europe) (SGB Enhanced) ROM (1,048,576 bytes, SHA-256
5ca7ba01...) and the frozen PyBoy 2.6.1 save state (`<rom>.gb.state`, generated
with the pinned PyBoy version) are required; the adapter verifies the ROM
hash/size and the save-state file before constructing the environment and fails
closed when either is missing or wrong. The pinned save states are bundled. The ROM is supplied locally.

Two compatibility details are handled here and documented in the benchmark
README: (1) PyBoy 2.6.1 needs direction/button taps held for several frames,
while upstream uses two one-tick directional taps or one action tap, so the adapter binds a
longer-tap `_take_action` to the native env; (2) the pinned upstream env updates
`previous_map_id`/`battle_started` in reward computation before its termination
check, so some battle endings do not set native `terminated`;
the adapter records those objective events itself and seals the episode.
"""
import hashlib
import importlib.metadata
import os
import sys
import types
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


def _take_action_compat(env, action):
    """PyBoy 2.6.1-compatible single native button press (longer than one tick)."""
    if action == 0:
        return
    button = env.action_map[action]
    if button is None:
        return
    env.pyboy.button_press(button)
    for _ in range(6):
        env.pyboy.tick()
    env.pyboy.button_release(button)
    for _ in range(21):
        env.pyboy.tick()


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
        self.runs_required = int(instance.get('runs_required') or (self.runs if self.family == 'starter-sweep' else 1))
        self.per_run_steps = int(instance['per_run_steps'])
        self.max_steps = int(instance['native_max_steps'])
        self._raw = PokemonRedEnv(rom_path=instance['rom_path'], render_mode='rgb_array',
                                  headless=True, training_mode=instance['training_mode'])
        # PyBoy 2.6.1 requires a multi-frame button tap for the native button
        # actions to register; replace the pinned one-frame tap semantics.
        self._raw._take_action = types.MethodType(_take_action_compat, self._raw)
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
        self.run_index = -1
        self.run_steps = 0
        self.run_results = []
        self.run_reward = 0.0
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
        self.start_map_id = info.get('map_id')
        self._setup_run(0, initial=True)

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Latest grayscale screen as one 80x72 PNG. No visited mask or stack is returned.'}

    def _rgb(self):
        obs = np.asarray(self.obs)
        if obs.ndim == 2:
            gray = obs
        elif obs.ndim == 3 and obs.shape[-1] >= 2:
            gray = obs[..., -2]
        else:
            gray = obs[..., 0]
        if gray.dtype != np.uint8:
            gray = gray.astype(np.uint8)
        return np.repeat(gray[:, :, None], 3, axis=2)

    def observe(self):
        rgb = self._rgb()
        return {'image_png_base64': png(rgb), 'image_height': int(rgb.shape[0]),
                'image_width': int(rgb.shape[1])}

    def _setup_run(self, index, initial=False):
        if not initial:
            obs, info = self.env.reset()
            self.obs, self.info = obs, info
        self.run_index = index
        self.run_steps = 0
        self.run_reward = 0.0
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
        self.start_map_id = self.info.get('map_id')
        self._update_story()

    @staticmethod
    def _party_alive(memory):
        """True when at least one party Pokemon has current HP > 0."""
        try:
            count = int(memory.get_party_count())
        except Exception:
            return False
        for index in range(count):
            base = 0xD16C + 44 * index
            try:
                hp = (int(memory.read_byte(base)) << 8) | int(memory.read_byte(base + 1))
            except Exception:
                continue
            if hp > 0:
                return True
        return False

    def _update_story(self):
        memory = getattr(self._raw, 'memory', None)
        if memory is None:
            return
        try:
            map_id = int(self.info.get('map_id') or 0)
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
                try:
                    self.battle_hp_at_end = int(memory.get_first_pokemon_hp())
                except Exception:
                    self.battle_hp_at_end = None
                if map_id not in MAP_HOUSE and self.battle_hp_at_end and self.battle_hp_at_end > 0:
                    self.rival_battle_won = True
            self.story_complete = bool(self.starter in STARTER_MASK and self.visited_outside
                                       and self.visited_lab and self.rival_battle_won)
        except Exception:
            self.story_complete = False

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        if action not in ACTIONS:
            raise ValueError('unknown PokeRL action: ' + str(action))
        obs, reward, terminated, truncated, info = self.env.step(ACTIONS.index(action))
        self.obs, self.info = obs, info
        self.steps += 1
        self.run_steps += 1
        reward = float(reward)
        self.run_reward += reward
        self.total_reward += reward
        native_terminated = bool(terminated)
        native_truncated = bool(truncated)
        self._update_story()
        if self.family in ('house-exit', 'rival-battle'):
            if self.family == 'house-exit':
                run_won = bool(self.info.get('map_id') == MAP_OUTSIDE)
            else:
                run_won = bool(self.rival_battle_won)
            run_done = bool(run_won or native_terminated or native_truncated
                            or self.run_steps >= self.per_run_steps)
            run_native_done = bool(run_won or native_terminated)
            run_truncated = bool(not run_native_done and
                                 (native_truncated or self.run_steps >= self.per_run_steps))
        elif self.family == 'reach-viridian':
            run_won = bool(self.start_map_id == MAP_OUTSIDE and self.visited_route1
                           and self.reached_viridian and self.party_alive
                           and self.info.get('map_id') == MAP_VIRIDIAN)
            # A blackout ends this exam even if the native game allows recovery.
            run_native_done = run_won or not self.party_alive
            run_truncated = not run_native_done and self.run_steps >= self.per_run_steps
            run_done = run_native_done or run_truncated
        else:
            run_won = bool(self.story_complete)
            run_done = bool(run_won or self.run_steps >= self.per_run_steps)
            run_native_done = run_won
            run_truncated = bool(not run_won and self.run_steps >= self.per_run_steps)
        if run_done:
            self.run_results.append({'won': int(run_won), 'starter': self.starter,
                                     'story_complete': int(self.story_complete),
                                     'steps': self.run_steps, 'terminated': int(run_native_done)})
            if self.starter in STARTER_MASK:
                self.starters_mask |= STARTER_MASK[self.starter]
            if self.run_index + 1 < self.runs:
                self._setup_run(self.run_index + 1)
                return Transition(reward, False, False)
            self.ended = True
            self.native_done = run_native_done
            self.terminated = run_native_done
            self.truncated = run_truncated
            return Transition(reward, bool(run_native_done), bool(run_truncated))
        return Transition(reward, False, False)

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
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'map_id': info.get('map_id'), 'player_x': info.get('player_x'),
                'player_y': info.get('player_y'),
                'in_grass': bool(info.get('in_grass', False)),
                'in_battle': bool(info.get('in_battle', False)),
                'battle_seen': self.battle_seen, 'battle_hp_at_end': self.battle_hp_at_end,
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
                'runs_played': len(self.run_results), 'runs_total': self.runs,
                'runs_complete': sum(r['won'] for r in self.run_results),
                'starters_mask': int(self.starters_mask),
                'per_run_steps': self.per_run_steps,
                'native_done': bool(self.native_done)}

    def fingerprint(self):
        info = self.info
        return state_hash({'adapter': 'pokerl', 'family': self.instance['family'],
                           'runs': self.runs, 'per_run_steps': self.per_run_steps,
                           'steps': 0,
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
