from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import qualifies
from runtime_files import validate
from spectator import draw

DIRECTIONS = ("a", "d", "w", "s", "a+w", "d+w", "a+s", "d+s")
TOOLS = ("space", "e", "space+e")
KEYS = ["wait", *TOOLS, *DIRECTIONS]
KEYS.extend(f"{direction}+{tool}" for direction in DIRECTIONS for tool in TOOLS)
# Unsuffixed commands keep the 16-tick duration used by recorded routes.
ACTIONS = KEYS + [f"{keys}:{n}" for keys in KEYS for n in range(1, 17)]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.seed = instance["seed"]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("CRABISLAND_PATH", "/opt/crabisland")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("beach.cjs")), str(self.page), str(self.seed)],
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
        status = "WIN" if self.success() else ("LOSS" if self.state["hp"] < 0 else "PLAY")
        return deepcopy({**self.state, "status": status})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or self.state["hp"] < 0):
            raise ValueError("Invalid input or closed episode")
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), terminated=self.state["hp"] < 0,
                          policy_stop=self.success())

    def metrics(self):
        return deepcopy({"family": self.family, "win": int(self.success()),
                         **{k: self.state[k] for k in ("wood", "blocks", "hp", "crabs")}})

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.seed, self.state])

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
