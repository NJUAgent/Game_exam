"""Single-session bridge to the external Golden Hour Skatepark modules."""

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

HOST = Path(__file__).with_name("park.mjs")
ACTIONS = [direction + drive + button or "coast"
           for direction in ("", "left", "right")
           for drive in ("", "push", "brake")
           for button in ("", "crouch", "flip", "grind", "manual")]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.trail = []
        self.history = state_hash([self.family, instance["seed"]])
        folder = Path(os.environ.get("SKATEPARK_PATH", "/opt/skatepark")).resolve()
        validate(folder)
        self.proc = subprocess.Popen(["node", str(HOST), str(folder)], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        self.state = json.loads(self.proc.stdout.readline())
        self.trail = self.trail[-12:] + [self.state["position"]]
        if self.state["controls"] != "pro":
            raise ValueError("Expected the original Pro controls")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        status = "BAIL" if self.state["mode"] == "bail" else "PLAY"
        return deepcopy({**self.state, "status": status, "target": TARGETS[self.family],
                         "performance": performance(self.state, self.family)})

    def success(self):
        return performance(self.state, self.family) == 1

    def step(self, action):
        if action not in ACTIONS or self.steps >= self.limit or self.state["mode"] == "bail":
            raise ValueError("Unknown skatepark input or closed run")
        before = performance(self.state, self.family)
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self._receive()
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(performance(self.state, self.family) - before, self.state["mode"] == "bail")

    def metrics(self):
        fields = ("controls", "ticks", "mode", "speed", "line", "pending", "last", "banked",
                  "best", "total", "banks")
        return {"family": self.family, "win": int(self.success()),
                "performance": performance(self.state, self.family),
                **{key: deepcopy(self.state[key]) for key in fields}}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state])

    def frame(self):
        return draw(self.observe(), self.family, self.steps, self.limit, self.trail)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
