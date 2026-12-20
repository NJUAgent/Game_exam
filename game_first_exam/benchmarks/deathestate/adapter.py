from copy import deepcopy
import json
import os
import re
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import LEVELS
from runtime_files import validate
from spectator import draw

PATTERN = '(?:road (?:[0-9]|1[0-4]),(?:[0-9]|1[0-4]),(?:[0-9]|1[0-4]),(?:[0-9]|1[0-4])|put (?:[0-9]|1[0-4]),(?:[0-9]|1[0-4])|skip|rotate|done)'


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.levels = LEVELS[self.family]
        self.steps = self.cleared = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("DEATHESTATE_PATH", "/opt/deathestate")))
        self._start()

    def _start(self):
        self.level = self.levels[self.cleared]
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("game.cjs")), str(self.page), str(self.level)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": PATTERN, "max_length": 32}}

    def success(self):
        return self.cleared == len(self.levels)

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["lost"] else "PLAY")
        return deepcopy({**self.state, "level": self.level, "levels": self.levels,
                         "cleared": self.cleared, "status": status})

    def step(self, action):
        if (type(action) is not str or not re.fullmatch(PATTERN, action) or self.success()
                or self.steps >= self.limit or self.state["lost"]):
            raise ValueError("Invalid decision or closed episode")
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        if self.state["won"]:
            self.cleared += 1
            if not self.success():
                self.close()
                self._start()
        return Transition(int(self.success()), self.success() or self.state["lost"])

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "decisions": self.steps,
                "level": self.level, "cleared": self.cleared,
                "covered": self.state["covered"], "won": self.state["won"], "lost": self.state["lost"]}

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
