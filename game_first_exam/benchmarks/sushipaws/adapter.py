"""One 75-second Sushi Paws round against the original computer players."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import RANK_POINTS, score
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("diner.mjs")
ACTIONS = {
    ("wait" if d == -1 else f"d{d}") + dash + eat: [d, bool(dash), bool(eat)]
    for d in range(-1, 16) for dash in ("", "+dash") for eat in ("", "+eat")
}


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.bites = []
        self.history = state_hash([self.family, instance["seed"]])
        root = Path(os.environ.get("SUSHIPAWS_PATH", "/opt/sushipaws")).resolve()
        validate(root)
        self.proc = subprocess.Popen(["node", str(HOST), str(root), str(instance["seed"])], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        self.state = json.loads(self.proc.stdout.readline())
        if self.state["ticks"] != min(4501, 15 * self.steps):
            raise ValueError("Unexpected game clock")
        bite = self.state["bite"]
        if bite and (not self.bites or self.bites[-1] != bite):
            self.bites.append(bite)

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def round_score(self):
        return score(self.state, [cat["score"] for cat in self.state["cats"]])

    def success(self):
        return self.round_score() == 1

    def observe(self):
        status = "WIN" if self.success() else ("FINAL" if self.state["done"] else "PLAY")
        return deepcopy({**self.state, "status": status, "round_score": self.round_score(),
                         "target": {"rank_points": list(RANK_POINTS), "share_cap": 0.5}})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or self.state["done"]):
            raise ValueError("Unknown Sushi Paws action or closed episode")
        before = self.round_score()
        self.proc.stdin.write(json.dumps(ACTIONS[action]) + "\n")
        self.proc.stdin.flush()
        self.steps += 1
        self._receive()
        self.history = state_hash([self.history, action])
        return Transition(self.round_score() - before, self.state["done"])

    def metrics(self):
        fields = ("ticks", "done", "rank", "score", "eaten", "best", "golden", "wasabiHits")
        return deepcopy({"family": self.family, "win": int(self.success()), "bites": self.bites,
                         "round_score": self.round_score(),
                         "scores": [c["score"] for c in self.state["cats"]],
                         **{key: self.state[key] for key in fields}})

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state, self.bites])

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
