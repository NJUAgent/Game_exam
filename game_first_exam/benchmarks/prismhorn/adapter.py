"""A continuous sequence of native PRISMHORN waves per independent episode."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, score
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("valley.mjs")
DIRECTIONS = ["up", "down", "left", "right", "upleft", "upright", "downleft", "downright"]
MOVES = ["wait"] + DIRECTIONS + ["tap" + name for name in DIRECTIONS]
ACTIONS = [move + width + flare for move in MOVES
           for width in ("", "+narrow", "+wide") for flare in ("", "+flare")] + list("123456") + ["enter"]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.earnings = [0]
        self.ledger = []
        self.history = state_hash([self.family, instance["seed"]])
        root = Path(os.environ.get("PRISMHORN_PATH", "/opt/prismhorn")).resolve()
        validate(root)
        self.proc = subprocess.Popen(["node", str(HOST), str(root), str(instance["seed"])],
                                     text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        self.state = json.loads(self.proc.stdout.readline())
        if self.state["screen"] not in ("play", "prism"):
            raise ValueError("Unexpected native screen")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def _score(self):
        return score(self.family, self.earnings, self.state["wave"] - 1)

    def _done(self):
        return self.state["wave"] > TARGETS[self.family][0]

    def success(self):
        return self._score() == 1

    def observe(self):
        waves, goal = TARGETS[self.family]
        return deepcopy({**self.state, "target": {"waves": waves, "light": goal},
                         "cleared": self.state["wave"] - 1, "earnings": self.earnings,
                         "score": self._score(),
                         "status": "FINISHED" if self._done() else self.state["screen"].upper()})

    def step(self, action):
        if action not in ACTIONS or self._done() or self.steps >= self.limit:
            raise ValueError("Unknown PRISMHORN input or closed run")
        before, previous = self.state, self._score()
        print(json.dumps(action), file=self.proc.stdin, flush=True)
        self._receive()
        self.steps += 1
        self.history = state_hash([self.history, action])
        if before["screen"] == "play":
            delta = [self.state[k] - before[k] for k in ("flare_ticks", "popped", "killed", "light")]
            self.ledger.append(delta)
            bonus = 12 + 6 * before["wave"] if self.state["screen"] == "prism" else 0
            self.earnings[-1] += delta[-1] - bonus
        else:
            self.ledger.append(action if action in ("enter", *"123456") else "idle")
            if action == "enter":
                self.earnings.append(0)
        return Transition(self._score() - previous, self._done())

    def metrics(self):
        fields = ("ticks", "screen", "wave", "flare_ticks", "vigour", "popped", "killed",
                  "light", "bands", "upgrades")
        return deepcopy({"family": self.family, "win": int(self.success()), "score": self._score(),
                         "cleared": self.state["wave"] - 1, "earnings": self.earnings, "ledger": self.ledger,
                         **{key: self.state[key] for key in fields}})

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state, self.ledger])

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
