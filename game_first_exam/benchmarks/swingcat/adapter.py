from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, qualifies
from runtime_files import validate
from spectator import draw

ACTIONS = ['wait', 'left', 'right', 'jump', 'hook0', 'hook1', 'hook2', 'hook3', 'hook4', 'hook5', 'hook6', 'hook7', 'hook8', 'hook9', 'hook10', 'hook11', 'hook12', 'hook13', 'hook14', 'hook15']


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = TARGETS[self.family][0]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("SWINGCAT_PATH", "/opt/swingcat")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("swing.cjs")), str(self.page), json.dumps(self.level)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
            self.grid = self.state.pop("grid")
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return qualifies(self.state, self.family)

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["falls"] > 0 or self.state["won"] else "PLAY")
        west = max(0, min(69, int(self.state["x"])-15))
        north = max(20, min(69, int(self.state["y"])+10))
        return deepcopy({**self.state, "status": status, "west": west, "north": north,
                         "terrain": [self.grid[j][west:west+31] for j in range(north, north-21, -1)]})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.success()
                or self.steps >= self.limit or self.state["falls"] > 0 or self.state["won"]):
            raise ValueError("Invalid input or closed episode")
        print(ACTIONS.index(action), file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), self.success() or self.state["falls"] > 0 or self.state["won"])

    def metrics(self):
        return deepcopy({"family": self.family, "win": int(self.success()),
                         **{k: self.state[k] for k in ("x", "y", "grounded", "rope", "won", "falls", "hooks", "swings", "reach")}})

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
