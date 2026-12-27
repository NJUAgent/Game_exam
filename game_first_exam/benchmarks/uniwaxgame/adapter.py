from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import LEVELS
from runtime_files import validate
from spectator import draw

ACTIONS = ["wait", "undo"] + [f"{prefix}{q},{r}" for prefix in ("", "i1,", "i12,")
                      for q in range(10) for r in range(10)]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = LEVELS[self.family]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("UNIWAXGAME_PATH", "/opt/uniwaxgame")))
        self._start(instance["seed"])

    def _start(self, seed):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("island.cjs")), str(self.page), str(self.level), str(seed)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return self.state["won"]

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["lost"] else "PLAY")
        return deepcopy({**self.state, "status": status})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or self.state["lost"]):
            raise ValueError("Invalid destination or closed episode")
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), self.success() or self.state["lost"])

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "decisions": self.steps,
                **{k: self.state[k] for k in ("level", "result", "lost", "hasKey", "enemyKey")}}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.level, self.state])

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
