"""Send one arrow key at a time to the original Escape the Pit scripts."""
import json
import subprocess
from copy import deepcopy
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, progress
from spectator import draw

ACTIONS = ("left", "right", "up", "down")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.target = TARGETS[self.family]
        self.limit = instance["max_steps"]
        self.step_count = 0
        self.changes = []
        self.last_key = None
        self.last_exit = None
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("engine.cjs"))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        try:
            self.state = self._read()
        except Exception:
            self.close()
            raise

    def _read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Native engine stopped before reporting a turn")
        return json.loads(line)

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        return {**deepcopy(self.state), "target_depth": self.target, "exit": [8, 4],
                "status": "WIN" if self.success() else "PLAY"}

    def step(self, action):
        if self.success() or action not in ACTIONS:
            raise ValueError("Expected one direction in an active episode")
        self.proc.stdin.write(action + "\n")
        self.proc.stdin.flush()
        state = self._read()
        self.step_count += 1
        before = progress(self.changes)
        self.last_key = action
        self.last_exit = self.state if state["event"] == "exit" else None
        if state["depth"] != self.state["depth"]:
            self.changes.append([self.step_count, state["event"], state["depth"]])
        self.state = state
        return Transition(progress(self.changes) - before, self.success())

    def metrics(self):
        return {"score": progress(self.changes), "family": self.family, "win": int(self.success()), "tick": self.step_count,
                "depth": self.state["depth"], "escaped": self.state["escaped"],
                "changes": deepcopy(self.changes)}

    def success(self):
        return self.state["depth"] == self.target and self.state["event"] == "exit"

    def fingerprint(self):
        return state_hash([self.observe(), self.metrics()])

    def frame(self):
        return draw(self.observe(), self.last_exit, self.last_key, self.step_count, self.limit)

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=3)
        except (BrokenPipeError, subprocess.TimeoutExpired):
            self.proc.kill()
            self.proc.wait()
        finally:
            self.proc.stdout.close()
