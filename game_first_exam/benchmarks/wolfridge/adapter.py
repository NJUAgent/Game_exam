"""Single-rider snowboard adapter for Wolf Ridge's native capture interface."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, performance
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("ride.mjs")
ACTIONS = [direction + button or "coast" for direction in ("", "left", "right")
           for button in ("", "grab", "tap", "tapgrab", "jump", "jumpgrab")]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        folder = Path(os.environ.get("WOLFRIDGE_PATH", "/opt/wolf"))
        validate(folder)
        self.proc = subprocess.Popen(["node", str(HOST), str(folder.resolve()),
                                      str(instance["seed"])], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        self.state = json.loads(self.proc.stdout.readline())
        if self.state["mode"] != "board":
            raise ValueError("Unexpected equipment")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        status = "OVER" if self.state["over"] else "PLAY"
        return deepcopy({**self.state, "status": status, "target": TARGETS[self.family],
                         "performance": performance(self.state, self.family)})

    def success(self):
        return performance(self.state, self.family) == 1

    def step(self, action):
        if self.steps >= self.limit or self.state["over"] or action not in ACTIONS:
            raise ValueError("Run complete or unknown snowboard input")
        before = performance(self.state, self.family)
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self._receive()
        self.history = state_hash([self.history, action])
        self.steps += 1
        return Transition(performance(self.state, self.family) - before, self.state["over"])

    def metrics(self):
        fields = ("mode", "ticks", "distance", "hp", "coins", "best", "points", "tricks",
                  "crashes", "over", "grounded", "crashed")
        return {"family": self.family, "win": int(self.success()),
                "performance": performance(self.state, self.family),
                **{k: self.state[k] for k in fields}}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state])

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
