"""Single-player Fishing Trouble adapter using the publisher's native game."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import PRICES, TARGETS, lost, progress, qualifies
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("driver.mjs")
ACTIONS = ("wait", "up", "down", "left", "right", "use",
           "up_left", "up_right", "down_left", "down_right")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        folder = Path(os.environ.get("FISHINGTROUBLE_PATH", "/opt/fishingtrouble"))
        validate(folder)
        self.proc = subprocess.Popen(["node", str(HOST), str(folder.resolve())], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        self.state = json.loads(self.proc.stdout.readline())
        if self.state["phase"] not in ("cast", "dive", "arrows", "shop"):
            raise ValueError("Unexpected Fishing Trouble phase")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        status = "WIN" if self.success() else "LOSS" if lost(self.state, self.family) else "PLAY"
        public = {k: v for k, v in self.state.items() if k not in ("sales", "pending")}
        return deepcopy({**public, **progress(self.state, self.family),
                         "status": status, "target": TARGETS[self.family]})

    def success(self):
        return qualifies(self.state, self.family)

    def step(self, action):
        if self.success() or lost(self.state, self.family) or action not in ACTIONS:
            raise ValueError("Fishing exam complete or unknown input")
        before = progress(self.state, self.family)["score"]
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self._receive()
        self.history = state_hash([self.history, action])
        self.steps += 1
        won = self.success()
        reward = progress(self.state, self.family)["score"] - before
        return Transition(reward, won or lost(self.state, self.family))

    def metrics(self):
        fields = ("phase", "days", "ticks", "gold", "earned", "instant", "caught", "missed",
                  "best", "deepest", "landed", "paid", "sales", "pending", *PRICES)
        return {"family": self.family, "win": int(self.success()), **progress(self.state, self.family),
                **{key: deepcopy(self.state[key]) for key in fields}}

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
