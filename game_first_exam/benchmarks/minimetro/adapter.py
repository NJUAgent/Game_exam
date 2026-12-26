"""One player episode. Only the cached fast RGB observation crosses the service boundary."""
import importlib.metadata
import re
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash
from instance_schema import TASKS

# Upstream uses top-level imports within src. Keep this directory private to sim.
sys.path.insert(0, str(Path(__file__).resolve().parent / "native"))
from rl.player_env import PlayerPixelEnv

ACTION = r"[0-7] (?:[0-9]|[1-9][0-9]|1[0-8][0-9]|19[01]) (?:[0-9]|[1-9][0-9]|10[0-7])"


class Adapter:
    def __init__(self, instance, assets=None):
        for name, version in instance["engine_versions"].items():
            if importlib.metadata.version(name) != version:
                raise ValueError(f"version mismatch: {name}")
        family = instance["family"]
        self.env = PlayerPixelEnv(map_id=family, map_definition_version=instance["map_version"])
        if (self.env.protocol_fingerprint != "69c604ac62d46d4a2339b3efad239372c61d0eb52e45ce6c9b6cf8da946dea8f"
                or self.env.task_fingerprint != TASKS[family]):
            raise ValueError("upstream player protocol changed")
        self.seed = instance["seed"]
        pixels, self.info = self.env.reset(seed=self.seed)
        self.image = np.ascontiguousarray(pixels.transpose(1, 2, 0))

    def spec(self):
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(images=True, action_mode="text", native_truncation=True).to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION, "max_length": 9},
                "observation": "192x108 RGB player pixels. Submit k x y in pixel coordinates."}

    def observe(self):
        return {"image_png_base64": png(self.image)}

    def step(self, action):
        if not isinstance(action, str) or not re.fullmatch(ACTION, action):
            raise ValueError("expected k x y")
        pixels, reward, terminated, truncated, self.info = self.env.step(np.array(action.split(), dtype=np.int64))
        self.image = np.ascontiguousarray(pixels.transpose(1, 2, 0))
        if terminated or truncated:
            episode = self.info["game_episode"]
            if episode["seed"] != self.seed or any(episode[k] != v for k, v in self.metrics().items()):
                raise ValueError("inconsistent native episode")
        return Transition(float(reward), terminated, truncated)

    def metrics(self):
        game = self.env._mediator
        return {"deliveries": game.deliveries, "simulation_time_ms": game.time_ms}

    def success(self):
        return self.metrics()["deliveries"] > 0

    def fingerprint(self):
        return state_hash({"task": self.info["task_fingerprint"], "seed": self.seed,
                           "pixels": self.image.tobytes(), "decision": self.info["decision"],
                           "cursor": self.info["cursor"], "down": self.info["pointer_down"], **self.metrics()})

    def frame(self):
        return self.image

    def close(self):
        self.env.close()
