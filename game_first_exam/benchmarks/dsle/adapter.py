"""Thin DSLE adapter: one frozen boss encounter against the native Dark Souls engine.

The native environment (ConnAALL/dsle, unmodified) runs Dark Souls: Remastered
under Wine inside its own container; this adapter is the Gymnasium client. The
boss, scenario save (standard/boosted), observation mode, action cadence and the
native action limit are frozen by the instance. The agent sees only the declared
image observation; HP readings, damage accounting and the native verdict stay
inside the trusted sim.

The pinned `initial_state_sha256` in the frozen instance is a calibration
placeholder: it is guaranteed to mismatch the live fingerprint until the instance
is recalibrated against a running DSLE deployment (fail closed, see the benchmark
README).
"""
import importlib.metadata
import os

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

# The native Discrete(14) action space, index order preserved.
ACTIONS = [
    'move_forward', 'move_left', 'move_backward', 'move_right',
    'light_attack', 'strong_attack', 'heal', 'backstep',
    'roll_forward', 'roll_left', 'roll_backward', 'roll_right',
    'left_click', 'right_click',
]

KILL_FAMILIES = ('asylum-kill', 'asylum-stock')
DAMAGE_TARGETS = {'asylum-25pct': 0.25}


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('dsle dependency version mismatch: ' + name)
        import dsle

        self.env = dsle.make(
            instance['boss'],
            runtime=instance['runtime'],
            instance=instance['native_instance'],
            difficulty=instance['difficulty'],
            obs_mode=instance['obs_mode'],
            action_ms=instance['action_ms'],
            max_steps=instance['native_max_steps'],
            auto_lock_on=True,
            socket_path=os.environ.get('DSLE_SOCKET_PATH', instance['socket_path']),
            token_file=os.environ.get('DSLE_TOKEN_FILE', instance['token_file']),
        )
        if self.env.action_space.n != 14:
            self.env.close()
            raise ValueError('unexpected native DSLE action space')
        self.obs, self.info = self.env.reset()
        self.total_return = 0.0
        self.ended = False

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='enum', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Native DSLE grayscale game frame (800x600) as PNG base64.'}

    def _frame(self):
        gray = np.asarray(self.obs)
        if gray.ndim == 3:   # native grayscale observation is (1, H, W) channel-first
            gray = gray[0]
        return np.repeat(gray[:, :, None], 3, axis=2)

    def observe(self):
        rgb = self._frame()
        return {'image_png_base64': png(rgb), 'image_height': int(rgb.shape[0]),
                'image_width': int(rgb.shape[1])}

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        self.obs, reward, terminated, truncated, self.info = self.env.step(ACTIONS.index(action))
        self.total_return += float(reward)
        self.ended = bool(terminated or truncated)
        return Transition(float(reward), bool(terminated), bool(truncated))

    def _boss_damage_fraction(self):
        dealt = self.info.get('boss_damage_dealt')
        maximum = self.info.get('boss_hp_max') or 1
        return 0.0 if dealt is None else float(dealt) / float(maximum)

    def success(self):
        family = self.instance['family']
        if family in KILL_FAMILIES:
            return bool(self.info.get('boss_defeated'))
        # The damage exam also requires survival: the player must be alive when
        # the episode ends (a trade of 25%+ damage for the player's own life fails).
        damage = self._boss_damage_fraction() >= DAMAGE_TARGETS[family] - 1e-9
        return damage and not self.info.get('player_dead', False)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_return': self.total_return, 'native_steps': int(self.info.get('step', 0)),
                'boss_damage_fraction': self._boss_damage_fraction(),
                'player_dead': bool(self.info.get('player_dead', False)),
                'player_hp': int(self.info.get('player_hp', 0)),
                'player_hp_max': int(self.info.get('player_hp_max', 0)),
                'boss_hp': int(self.info.get('boss_hp', 0)),
                'boss_hp_max': int(self.info.get('boss_hp_max', 0)),
                'terminated_reason': self.info.get('terminated_reason'),
                'truncated_reason': self.info.get('truncated_reason')}

    def fingerprint(self):
        # Audit-only summary of the live native state; never forwarded to the agent.
        return state_hash({'adapter': 'dsle', 'boss': self.instance['boss'],
                           'difficulty': self.instance['difficulty'],
                           'native_instance': self.instance['native_instance'],
                           'step': int(self.info.get('step', 0)),
                           'player_hp': self.info.get('player_hp'),
                           'player_hp_max': self.info.get('player_hp_max'),
                           'boss_hp': self.info.get('boss_hp'),
                           'boss_hp_max': self.info.get('boss_hp_max'),
                           'player_location': self.info.get('player_location')})

    def frame(self):
        return self._frame()

    def close(self):
        self.env.close()
