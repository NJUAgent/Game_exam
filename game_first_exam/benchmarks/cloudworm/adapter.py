from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import ROOMS
from runtime_files import validate
from spectator import draw

COMMAND = (r"(?:left|right|wait|jump|jumpleft|jumpright|grab|tapleft|tapright|"
           r"(?:cold|warm):(?:[0-9]|[1-9][0-9]|[12][0-9]{2}|3[0-5][0-9])(?:\.[0-9]{1,2})?)")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = ROOMS[self.family]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("CLOUDWORM_PATH", "/opt/cloudworm")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("sky.cjs")), str(self.page), str(self.level)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline(), parse_float=lambda n: round(float(n), 9))
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": COMMAND, "max_length": 11}}

    def success(self):
        return self.state["won"]

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["lost"] else "PLAY")
        return deepcopy({**self.state, "status": status})

    def step(self, action):
        if (type(action) is not str or not re.fullmatch(COMMAND, action) or self.success()
                or self.steps >= self.limit or self.state["lost"]):
            raise ValueError("Invalid input or closed episode")
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline(), parse_float=lambda n: round(float(n), 9))
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), self.success() or self.state["lost"])

    def metrics(self):
        player = self.state["player"]
        return {"family": self.family, "win": int(self.success()),
                "room": self.level, "lost": self.state["lost"],
                "feet": [player["x"] + 8.5, player["y"] + 20],
                "frames": self.state["frames"], "exit": list(self.state["exit"])}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.level, self.state])

    def frame(self):
        return draw(self.observe(), self.family, self.steps, self.limit)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
