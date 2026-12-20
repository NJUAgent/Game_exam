"""One keyboard decision per call into the original turn-based game."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import COUNTERS, FLAGS, MANSIONS, closed, score
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("engine.cjs")
DIRECTIONS = ["up", "down", "left", "right"]
ACTIONS = DIRECTIONS + ["leap_" + d for d in DIRECTIONS] + ["wait"]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        folder = Path(os.environ.get("LLLOOOT_PATH", "/opt/lllooot")).resolve()
        validate(folder)
        self.level = MANSIONS[self.family][0]
        self.proc = subprocess.Popen(
            ["node", str(HOST), str(folder), str(instance["seed"]), str(self.level)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        self.state = json.loads(self.proc.stdout.readline())
        if self.state["level"] != self.level:
            raise ValueError("Unexpected mansion")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        public = self.state.copy()
        del public["cells"], public["seen"]
        public["score"] = score(self.state)
        public["status"] = "ESCAPED" if public["escaped"] else "LOSS" if not public["hp"] else "PLAY"
        return deepcopy(public)

    def success(self):
        return score(self.state) == 1

    def step(self, action):
        if closed(self.state) or self.steps >= self.limit or action not in ACTIONS:
            raise ValueError("Mansion closed or unknown action")
        before = score(self.state)
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self._receive()
        self.history = state_hash([self.history, action])
        self.steps += 1
        return Transition(score(self.state) - before, closed(self.state))

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "score": score(self.state),
                **{k: self.state[k] for k in COUNTERS + FLAGS}}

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
