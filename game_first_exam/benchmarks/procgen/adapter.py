"""One native Gym3 episode, with only RGB as the public observation."""
from importlib.metadata import version
import numpy as np
from procgen import ProcgenGym3Env
from contracts import Transition
from encoding import png, state_hash
from instance_schema import CAPABILITIES, ENGINE_VERSIONS, GOALS

ACTIONS = ("LEFT_DOWN", "LEFT", "LEFT_UP", "DOWN", "NOOP", "UP",
           "RIGHT_DOWN", "RIGHT", "RIGHT_UP", "D", "A", "W", "S", "Q", "E")


class Adapter:
    def __init__(self, instance, assets=None):
        for library, expected in ENGINE_VERSIONS.items():
            if version(library) != expected:
                raise ValueError(f"Procgen dependency mismatch: {library}")
        self.instance = instance
        self.env = ProcgenGym3Env(
            num=1, env_name=instance["game"], num_levels=1,
            start_level=instance["seed"], rand_seed=instance["seed"],
            num_threads=1, distribution_mode=instance["distribution_mode"],
            use_sequential_levels=False, paint_vel_info=False,
        )
        try:
            _, obs, first = self.env.observe()
            if not first[0] or int(self.env.get_info()[0]["level_seed"]) != instance["seed"]:
                raise ValueError("Procgen did not start at the frozen level")
            self._set_frame(obs["rgb"][0])
        except Exception:
            self.close()
            raise
        self.ended = self.completed = False
        self.total_return = 0.0

    def _set_frame(self, frame):
        if frame.shape != (64, 64, 3) or frame.dtype != np.uint8:
            raise ValueError("Unexpected Procgen RGB profile")
        self.image = frame.copy()

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "enum": list(ACTIONS)},
                "goal": GOALS[self.instance["game"]]}

    def frame(self):
        return self.image.copy()

    def observe(self):
        return {"image_png_base64": png(self.image)}

    def step(self, action):
        if self.ended:
            raise ValueError("Procgen episode is closed")
        self.env.act(np.array([ACTIONS.index(action)], dtype=np.int32))
        rewards, obs, first = self.env.observe()
        reward = float(rewards[0])
        self.total_return += reward
        self.ended = bool(first[0])
        if self.ended:
            info = self.env.get_info()[0]
            self.completed = bool(info["prev_level_complete"])
        else:
            self._set_frame(obs["rgb"][0])
        return Transition(reward, terminated=self.ended)

    def success(self):
        return self.completed

    def metrics(self):
        return {"native_return": self.total_return, "level_complete": self.completed,
                "native_episode_ended": self.ended}

    def fingerprint(self):
        return state_hash({"state": self.env.get_state()})

    def close(self):
        self.env.close()
