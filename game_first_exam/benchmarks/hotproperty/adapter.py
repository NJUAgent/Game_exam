"""Action-stepped Hot Property sessions using the external game modules."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGET, rescue_score
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("pilot.mjs")


def axis(a, b):
    return [""] + [duration + key for key in (a, b) for duration in ("tap", "half", "")]


ACTIONS = [("+".join(filter(None, (x, y))) or "wait") + drop
           for x in axis("left", "right") for y in axis("up", "down") for drop in ("", "+drop")]
LEDGER = ("extinguished", "saved", "burnt", "lost")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.awards = []
        self.history = state_hash([self.family, instance["seed"]])
        root = Path(os.environ.get("HOTPROPERTY_PATH", "/opt/hotproperty")).resolve()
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
        self.state["active"] = len(self.state["fires"])
        self.state["at_risk"] = sum(fire["price"] for fire in self.state["fires"])
        self.state["height_y"] = self.state["heli"][1]
        if self.state["burnt"] != len(self.state["ruins"]):
            raise ValueError("Missed a native window loss")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return rescue_score(self.state) == 1

    def observe(self):
        status = "WIN" if self.success() else "LOSS" if self.state["end"] else "PLAY"
        return deepcopy({**self.state, "status": status, "target": TARGET,
                         "rescue_score": rescue_score(self.state)})

    def step(self, action):
        if action not in ACTIONS or self.success() or self.state["end"] or self.steps >= self.limit:
            raise ValueError("Unknown Hot Property input or closed run")
        before = self.state
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self._receive()
        self.steps += 1
        self.history = state_hash([self.history, action])
        change = [self.state[key] - before[key] for key in LEDGER]
        if any(change):
            self.awards.append([self.steps, *change])
        won = self.success()
        return Transition(rescue_score(self.state) - rescue_score(before), won or self.state["end"] is not None)

    def metrics(self):
        fields = LEDGER + ("ticks", "end", "level", "hp", "active", "at_risk", "height_y", "total",
                           "river_litres", "water", "supply_gain", "capacity", "upgraded_at", "poured")
        return {"family": self.family, "win": int(self.success()), "awards": deepcopy(self.awards),
                "rescue_score": rescue_score(self.state),
                **{key: self.state[key] for key in fields}}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state, self.awards])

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
