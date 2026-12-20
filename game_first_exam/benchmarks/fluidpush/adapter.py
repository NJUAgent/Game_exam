from copy import deepcopy
import json
import sys
import math
import re
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import LEVELS, at_goal
from runtime_files import validate
from spectator import draw

POSITION = r"(?:-?[0-9]{1,2}|[12][0-9]{2}|3[0-4][0-9]|35[0-5])"
VECTOR = r"-?[0-9]{1,2}"
ACTION = rf"wait|{POSITION},{POSITION},{VECTOR},{VECTOR}"


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = LEVELS[self.family]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("FLUIDPUSH_PATH", "/opt/fluidpush")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            [os.environ.get("FLUIDPUSH_PYTHON", sys.executable), str(Path(__file__).with_name("flow.py")), str(self.page), str(self.level)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._read()
        except Exception:
            self.close()
            raise

    def _read(self):
        self.state = s = json.loads(self.proc.stdout.readline())
        self.surface = s.pop("frame")
        self.objects = s.pop("objects")
        if "terrain" in s:
            self.terrain = s.pop("terrain")
        s["goal"] = [128+108.8*j for j in s["goal"]]
        s["count"] = len(s["pixels"])
        s["gap"] = round(min((math.dist(q, s["goal"]) for q in s["pixels"]), default=400))
        s["center"] = [round(sum(q[i] for q in s["pixels"])/max(1, s["count"])) for i in (0, 1)]

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION}}

    def success(self):
        return self.state["won"]

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["end"] else "PLAY")
        return deepcopy({**self.state, "status": status, "level": self.level,
                         "terrain": self.terrain, "objects": self.objects})

    def step(self, action):
        if (type(action) is not str or not re.fullmatch(ACTION, action)
                or self.steps >= self.limit or self.state["end"]):
            raise ValueError("Invalid input or closed episode")
        drag = [0]*4 if action == "wait" else list(map(int, action.split(",")))
        print(json.dumps([*drag, 4]), file=self.proc.stdin, flush=True)
        self._read()
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), self.state["end"])

    def metrics(self):
        s = self.state
        return deepcopy({"family": self.family, "level": self.level, "win": int(self.success()),
                         "contact": at_goal(s["pixels"], s["goal"]),
                         **{k: s[k] for k in ("count", "gap", "end", "won", "center")}})

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.level, self.state])

    def frame(self):
        return draw(self.surface)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
