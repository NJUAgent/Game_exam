"""Expose original xx142-b2.exe levels through the action-stepped game protocol."""

import copy
import json
import subprocess
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import LEVELS
from spectator import draw

ENGINE = Path(__file__).with_name("engine.mjs")
ACTIONS = ("U", "D", "L", "R", "UL", "UR", "DL", "DR", "wait", "back")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.levels = LEVELS[self.family]
        self.limit = instance["max_steps"]
        self.cleared = []
        self.steps = 0
        self.proc = subprocess.Popen(["node", str(ENGINE)], text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._send(self.levels[0])
        except Exception:
            self.close()
            raise

    def _send(self, command):
        self.proc.stdin.write(json.dumps(command) + "\n")
        self.proc.stdin.flush()
        self.state = json.loads(self.proc.stdout.readline())

    def _record(self):
        obs = self.state["observation"]
        return {"level": obs["level"], "rewinds": self.state["rewinds"],
                "tick": obs["tick"], "contact": self.state["contact"]}

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        return {**copy.deepcopy(self.state["observation"]),
                "cleared": len(self.cleared), "total": len(self.levels),
                "status": "WIN" if self.success() else "PLAY"}

    def step(self, action):
        if self.success() or action not in ACTIONS:
            raise ValueError("Invalid input or completed exam")
        self._send(action)
        self.steps += 1
        if self.state["contact"] is not None:
            self.cleared.append(self._record())
            if not self.success():
                self._send(self.levels[len(self.cleared)])
        return Transition(int(self.success()), self.success())

    def success(self):
        return len(self.cleared) == len(self.levels)

    def metrics(self):
        records = self.cleared if self.success() else [*self.cleared, self._record()]
        return {"family": self.family, "levels": copy.deepcopy(records), "win": int(self.success())}

    def fingerprint(self):
        return state_hash([self.family, self.steps, self.state, self.cleared])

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
