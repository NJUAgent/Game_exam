from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import LEVELS
from runtime_files import validate
from spectator import draw

ACTIONS = [c + "_" + d for c in ("black", "yellow") for d in ("up", "down", "left", "right")]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.levels = LEVELS[self.family]
        self.steps = self.cleared = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("RONIKIRA_PATH", "/opt/ronikira")))
        self._start()

    def _start(self):
        self.level = self.levels[self.cleared]
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("grid.cjs")), str(self.page), str(self.level)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return self.cleared == len(self.levels)

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["lost"] else "PLAY")
        return deepcopy({**self.state, "level": self.level, "levels": self.levels,
                         "cleared": self.cleared, "status": status})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or self.state["lost"]):
            raise ValueError("Invalid swipe or closed episode")
        print(ACTIONS.index(action), file=self.proc.stdin, flush=True)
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
        return {"family": self.family, "win": int(self.success()), "swipes": self.steps,
                "level": self.level, "cleared": self.cleared,
                **{k: self.state[k] for k in ("coins", "total", "lost")}}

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
