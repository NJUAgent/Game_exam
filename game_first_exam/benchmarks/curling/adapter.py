"""Send one delivery to an external read-only Curling Simulator installation."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from events import GOALS, PAIRS, points
from spectator import draw

HERE = Path(__file__).resolve().parent
COMMAND = r"-?(?:[0-9]{1,3}|1[0-9]{3}|2[01][0-9]{2}|2200) (?:[5-9][0-9]{2}|[1-9][0-9]{3}|10000) -?1"


def verify_installation():
    game = Path(os.environ.get("RCB_CURLING_SRC", "/opt/game"))
    for name, digest in json.loads((HERE / "upstream.json").read_text()).items():
        if hashlib.sha256((game / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Curling Simulator revision mismatch")


class Adapter:
    def __init__(self, instance, assets=None):
        verify_installation()
        self.family = instance["family"]
        self.events = PAIRS[self.family]
        self.limit = instance["max_steps"] // len(self.events)
        self.tick = 0
        self.shots = [[], []]
        self.index = 0
        self.last = None
        self.proc = None
        self._open()

    def _open(self):
        self.close()
        event = self.events[self.index]
        self.proc = subprocess.Popen(["node", str(HERE / "engine.mjs"), event],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.sheet = json.loads(self.proc.stdout.readline())
        except BaseException:
            self.close()
            raise
        self.sheet["goal"] = GOALS.get(event, "gold")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": COMMAND}}

    def observe(self):
        return deepcopy({"drill": self.index + 1, "sheet": self.sheet, "last": self.last,
                         "attempts_left": 0 if self.finished() else self.limit - len(self.shots[self.index]),
                         "score": self.score()})

    def score(self):
        return sum(max((points(event, r["medal"]) for r in shots), default=0.0)
                   for event, shots in zip(self.events, self.shots)) / 2

    def _resolved(self):
        shots = self.shots[self.index]
        return len(shots) == self.limit or bool(shots and points(self.events[self.index], shots[-1]["medal"]) == 1)

    def finished(self):
        return self.index == 1 and self._resolved()

    def step(self, action):
        if self.finished() or not re.fullmatch(COMMAND, action):
            raise ValueError("Invalid delivery")
        old = self.score()
        self.proc.stdin.write(json.dumps([int(k) for k in action.split()]) + "\n")
        self.proc.stdin.flush()
        self.last = json.loads(self.proc.stdout.readline())
        self.last["id"] = self.events[self.index]
        self.tick += 1
        self.shots[self.index].append({"event": self.events[self.index], "medal": self.last["medal"],
                                       "metric": self.last["metric"], "cuts": self.sheet["thresholds"]})
        if self.index == 0 and self._resolved():
            self.index = 1
            self._open()
        return Transition(self.score() - old, policy_stop=self.finished())

    def success(self):
        return self.score() == 1

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "shots": deepcopy(self.shots),
                "tick": self.tick, "medal_score": self.score()}

    def frame(self):
        return draw(self.observe())

    def fingerprint(self):
        return state_hash([self.family, self.observe(), self.shots])

    def close(self):
        if self.proc is not None:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc.stdout.close()
            self.proc = None
