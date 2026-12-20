from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, qualifies, terminal
from runtime_files import validate
from spectator import draw

ACTIONS = (["pass", "end", "leave", "skip"] + [f"route{i}" for i in range(1, 5)]
           + [f"buy{i}" for i in range(1, 8)] + [f"take{i}" for i in range(1, 4)]
           + [f"use{i}{j}" for i in range(1, 10) for j in range(1, 6)])


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = TARGETS[self.family][0]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("DICEVAULT_PATH", "/opt/dicevault")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("dungeon.cjs")), str(self.page), str(self.level),
             TARGETS[self.family][1]],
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
        return qualifies(self.state, self.family)

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if terminal(self.state, self.family) else "PLAY")
        return deepcopy({**self.state, "status": status})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or terminal(self.state, self.family)):
            raise ValueError("Invalid input or closed episode")
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), terminal(self.state, self.family))

    def metrics(self):
        return deepcopy({"family": self.family, "win": int(self.success()),
                         **{k: self.state[k] for k in ("floor", "view", "hp", "gold", "deck")}})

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
