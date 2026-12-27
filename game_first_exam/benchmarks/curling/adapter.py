"""Drive the installed Curling Simulator through its live input handlers."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from events import ATTEMPTS, GOALS, PAIRS, points
from spectator import draw

HERE = Path(__file__).resolve().parent
COMMAND = (
    r"(?:aim -?[0-9]{1,4}(?:[.][0-9]{1,6})?|left|right|spin -?1|weight (?:guard|draw|freeze|takeout|peel)"
    r"|arm|charge (?:0|[1-9][0-9]{0,2})|release|cancel|wait [1-9][0-9]{0,2}|(?:coast|sweep) [1-9][0-9]{0,3})"
)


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
        self.limit = ATTEMPTS[self.family]
        self.tick = 0
        self.shots = [[], []]
        self.index = 0
        self.last = None
        self.applied = None
        self.proc = subprocess.Popen(["node", str(HERE / "engine.mjs")],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self._load()
        except BaseException:
            self.close()
            raise

    def _request(self, **command):
        self.proc.stdin.write(json.dumps(command) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def _load(self):
        event = self.events[self.index]
        self.sheet = self._request(load=event)
        self.sheet["goal"] = GOALS.get(event, "gold")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": COMMAND}}

    def observe(self):
        return deepcopy({"drill": self.index + 1, "sheet": self.sheet, "last": self.last, "applied": self.applied,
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
            raise ValueError("Invalid or late control")
        old = self.score()
        response = self._request(action=action)
        self.tick += 1
        event = self.events[self.index]
        self.applied = response["applied"]
        self.sheet = response["sheet"]
        self.sheet["goal"] = GOALS.get(event, "gold")
        if "result" in response:
            self.last = response["result"]
            self.shots[self.index].append({
                "event": event, "step": self.tick, "medal": self.last["medal"],
                "metric": self.last["metric"], "cuts": self.sheet["thresholds"],
            })
            if not self.finished():
                if self._resolved():
                    self.index += 1
                self._load()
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
