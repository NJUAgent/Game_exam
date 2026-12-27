from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, qualifies, closed
from runtime_files import validate
from spectator import draw

ACTIONS = [key + str(n) for key in "wasd" for n in range(1, 10)]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        page = validate(Path(os.environ.get("FLOCKHERD_PATH", "/opt/flockherd")))
        stream = TARGETS[self.family][0]
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("herd.cjs")), str(page), str(stream)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
            self.terrain = self.state.pop("terrain")
            self.world_hash = state_hash(self.terrain)
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return qualifies(self.state, self.family)

    def observe(self):
        x, y = self.state["player"]
        left, top = max(0, min(int(x)-11, 37)), max(0, min(int(y)-11, 105))
        terrain = [r[left:left+23] for r in self.terrain[top:top+23]]
        status = "WIN" if self.success() else ("LOSS" if closed(self.state, self.family) else "PLAY")
        return deepcopy({**self.state, "status": status, "origin": [left, top], "terrain": terrain})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS
                or self.steps >= self.limit or closed(self.state, self.family)):
            raise ValueError("Invalid input or closed episode")
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), closed(self.state, self.family))

    def metrics(self):
        return deepcopy({"family": self.family, "win": int(self.success()),
                         **{k: self.state[k] for k in ("player", "found", "following",
                                                       "lost", "failed", "finish")}})

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.world_hash, self.state])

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
