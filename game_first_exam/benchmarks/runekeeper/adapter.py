from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, qualifies
from runtime_files import validate
from spectator import draw

ACTIONS = ['x0', 'x1', 'x2', 'x3', 'x4', 'x5', 'y0', 'y1', 'y2', 'y3', 'y4', 'y5']


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level, _, self.minimum = TARGETS[self.family]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("RUNEKEEPER_PATH", "/opt/runekeeper")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("runes.cjs")), str(self.page), str(self.level)],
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
        return qualifies(self.state, self.family)

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["health"] < self.minimum else "PLAY")
        return deepcopy({**self.state, "status": status})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or self.state["health"] < self.minimum):
            raise ValueError("Invalid rune or closed episode")
        print(ACTIONS.index(action), file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), self.success() or self.state["health"] < self.minimum)

    def metrics(self):
        return {"family": self.family, "win": int(self.success()),
                "health": self.state["health"], "score": self.state["score"]}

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
