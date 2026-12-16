"""Thin PokeRL adapter: Pokemon Red on PyBoy with the PokeRL sequence environments.

Upstream: reddheeraj/PokemonRL at the pinned commit (unmodified pokemon_env.py).
The adapter wraps PokemonRedEnv(training_mode=...) and PokemonRedWrapper: the
agent sees the live game screen as a PNG and submits one of the 7 native button
actions. The Pokemon Red ROM (user supplied, not redistributed) and the
per-sequence save state are required; the frozen instance names the ROM path.
The frozen initial_state_sha256 is a calibration placeholder: it is guaranteed to
mismatch the live fingerprint until the instance is recalibrated against a real
ROM and save state (fail closed, see the benchmark README).
"""
import importlib.metadata
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

ACTIONS = ['noop', 'up', 'down', 'left', 'right', 'a', 'b']
FAMILY_MODES = {'house-exit': 'house_exit', 'pallet-town': 'exploration', 'rival-battle': 'battle'}
ENGINE_COMMIT = '7a6710d2cc1214e6cd606a9fc984ce789de32d2e'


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
        from pokemon_env import PokemonRedEnv, PokemonRedWrapper

        mode = FAMILY_MODES[instance['family']]
        env = PokemonRedEnv(rom_path=instance['rom_path'], render_mode='rgb_array',
                            headless=True, training_mode=mode)
        self.env = PokemonRedWrapper(env, stack_frames=instance['frame_stack'])
        obs, info = self.env.reset()
        self.obs = obs
        self.info = info
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.ended = False
        self.total_reward = 0.0
        self.start_map_id = info.get('map_id')
        self.battle_seen = bool(info.get('in_battle', False))
        self.battle_ended = False
        self.battle_hp_at_end = None

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Native Pokemon Red game screen as PNG (72x80, 4-frame stacked observation).'}

    def _rgb(self):
        obs = np.asarray(self.obs)
        if obs.ndim == 2:
            gray = obs
        elif obs.ndim == 3 and obs.shape[-1] >= 2:
            # latest stacked frame: (screen, visited mask); screen first (calibration TODO)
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

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        obs, reward, terminated, truncated, info = self.env.step(ACTIONS.index(action))
        self.obs, self.info = obs, info
        self.steps += 1
        self.total_reward += float(reward)
        if info.get('in_battle'):
            self.battle_seen = True
        elif self.battle_seen:
            self.battle_ended = True
            try:
                self.battle_hp_at_end = int(self.env.memory.get_first_pokemon_hp())
            except Exception:
                self.battle_hp_at_end = None
        self.ended = bool(terminated or truncated)
        return Transition(float(reward), bool(terminated), bool(truncated))

    def _objective_met(self):
        family = self.instance['family']
        if family == 'house-exit':
            return bool(self.ended and self.info.get('map_id') != self.start_map_id)
        if family == 'pallet-town':
            return bool(self.ended and self.info.get('in_grass'))
        # rival-battle: the battle ended; a win leaves the first party Pokemon alive
        return bool(self.battle_ended and (self.battle_hp_at_end or 0) > 0)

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
                'start_map_id': self.start_map_id}

    def fingerprint(self):
        info = self.info
        return state_hash({'adapter': 'pokerl', 'family': self.instance['family'],
                           'steps': self.steps,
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
