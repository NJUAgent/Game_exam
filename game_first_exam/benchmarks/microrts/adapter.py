"""Native MicroRTS grid interface with JSON commands for active source cells."""
import json
import os
import subprocess
import time
from pathlib import Path
from importlib.metadata import version

import numpy as np
from contracts import Capabilities, Transition
from encoding import state_hash
from jdk4py import JAVA_HOME

ACTION_PATTERN = r"\[\s*(?:\[\s*\d{1,3}(?:\s*,\s*\d{1,3}){7}\s*\](?:\s*,\s*\[\s*\d{1,3}(?:\s*,\s*\d{1,3}){7}\s*\])*)?\s*\]"


class Adapter:
    def __init__(self, instance, assets=None):
        if version("gym-microrts") != instance["engine_version"]:
            raise ValueError("MicroRTS version mismatch")
        self.display = None
        if not os.environ.get("DISPLAY"):
            self.display = subprocess.Popen(
                ["Xvfb", ":88", "-screen", "0", "1280x1024x24", "-ac", "-nolisten", "tcp"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(100):
                if self.display.poll() is not None:
                    raise RuntimeError("MicroRTS virtual display exited")
                if Path("/tmp/.X11-unix/X88").exists():
                    break
                time.sleep(0.02)
            else:
                self.display.terminate()
                self.display.wait(timeout=3)
                raise RuntimeError("MicroRTS virtual display did not start")
            os.environ["DISPLAY"] = ":88"
        os.environ.setdefault("JAVA_HOME", str(JAVA_HOME))
        # Gym-MicroRTS starts the JVM on import, after DISPLAY must be set.
        from gym_microrts import microrts_ai
        from gym_microrts.envs.vec_env import MicroRTSGridModeVecEnv
        self.env = MicroRTSGridModeVecEnv(
            num_selfplay_envs=0, num_bot_envs=1, max_steps=instance["native_max_steps"],
            ai2s=[getattr(microrts_ai, instance["opponent"])], map_paths=[instance["env_id"]],
            reward_weight=np.array([1, 0, 0, 0, 0, 0]),
        )
        self.board = self.env.reset()[0]
        self.outcome = 0
        self.terminal = False
        self.action_sizes = [int(count) for count in self.env.action_plane_space.nvec]
        self.offsets = np.cumsum([0, *self.action_sizes[:-1]])
        self.active_parameters = {0: (), 1: (1,), 2: (2,), 3: (3,), 4: (4, 5), 5: (6,)}
        self._cache_mask()

    def _cache_mask(self):
        self.mask = self.env.get_action_mask()[0]
        self.sources = set(map(int, np.flatnonzero(self.env.source_unit_mask[0])))

    def spec(self):
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(images=False, action_mode="text", native_truncation=True).to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION_PATTERN, "max_length": 4096},
                "width": self.env.width, "height": self.env.height,
                "action_sizes": self.action_sizes, "unit_types": self.env.utt}

    def observe(self):
        return {"board": self.board.tolist(),
                "action_mask": {str(cell): self.mask[cell].tolist() for cell in sorted(self.sources)}}

    def step(self, action):
        commands = np.zeros((1, self.env.width * self.env.height, len(self.action_sizes)), dtype=np.int32)
        used = set()
        for source, *values in json.loads(action):
            if source not in self.sources or source in used:
                continue
            if any(value >= size for value, size in zip(values, self.action_sizes)):
                continue
            kind = values[0]
            if not all(self.mask[source, self.offsets[index] + values[index]]
                       for index in (0, *self.active_parameters[kind])):
                continue
            used.add(source)
            commands[0, source] = values
        board, reward, done, _ = self.env.step(commands)
        self.terminal = bool(done[0])
        self.outcome = int(reward[0]) if self.terminal else 0
        if not self.terminal:
            self.board = board[0]
            self._cache_mask()
        return Transition(float(reward[0]), self.terminal and self.outcome != 0,
                          self.terminal and self.outcome == 0)

    def success(self):
        return self.outcome == 1

    def metrics(self):
        return {"success": int(self.success()), "outcome": self.outcome}

    def fingerprint(self):
        return state_hash({"board": self.board, "outcome": self.outcome,
                           "terminal": self.terminal})

    def frame(self):
        return self.env.render(mode="rgb_array")

    def close(self):
        try:
            self.env.close()
        finally:
            if self.display is not None:
                self.display.terminate()
                self.display.wait(timeout=3)
                os.environ.pop("DISPLAY", None)
