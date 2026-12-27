"""Pitch and throttle controls for one original Mission Control simulator session."""
import json
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from events import MISSIONS
from spectator import draw

PATTERN = r"(?:[0-9]|[1-8][0-9]|90) (?:[0-9]|[1-9][0-9]|100)"


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.mission, self.criteria = MISSIONS[self.family]
        self.limit = instance["max_steps"]
        self.tick = 0
        self.route = []
        self.proc = subprocess.Popen(["node", str(Path(__file__).with_name("engine.cjs")), self.mission],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self._sample()
        except BaseException:
            self.close()
            raise

    def _sample(self):
        self.state = json.loads(self.proc.stdout.readline())
        if self.state["mission"] != self.mission:
            raise ValueError("Unexpected flight")
        self.route.append((self.state["altitude"], self.state["speed"]))

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": PATTERN}}

    def observe(self):
        return {**self.state, "windows": {k: list(v) for k, v in self.criteria.items()},
                "moves_left": self.limit - self.tick, "score": self.score()}

    def step(self, action):
        if self.state["outcome"] != "flying" or re.fullmatch(PATTERN, action) is None:
            raise ValueError("Invalid flight command")
        previous = self.score()
        self.proc.stdin.write(json.dumps([int(n) for n in action.split()]) + "\n")
        self.proc.stdin.flush()
        self._sample()
        self.tick += 1
        return Transition(self.score() - previous, self.state["outcome"] != "flying")

    def score(self):
        if self.state["outcome"] != "mission_complete":
            return 0.1 if self.criteria and max(a for a, _ in self.route) >= 100_000 else 0.0
        passed = sum(self.state[key] is not None and self.state[key] >= low and
                     (high is None or self.state[key] <= high)
                     for key, (low, high) in self.criteria.items())
        return 1.0 if passed == len(self.criteria) else (0.6 if passed else 0.3)

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "tick": self.tick,
                "flight_score": self.score(), "peak": max(a for a, _ in self.route),
                "telemetry": dict(self.state)}

    def success(self):
        return self.score() == 1.0

    def frame(self):
        return draw(self.observe(), self.route)

    def fingerprint(self):
        return state_hash([self.family, self.tick, self.state, self.route])

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
