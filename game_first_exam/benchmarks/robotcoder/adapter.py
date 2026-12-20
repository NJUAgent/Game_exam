from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import LEVELS, fits, limits
from runtime_files import validate
from spectator import draw

ACTIONS = {"left": "<", "right": ">", "go": "_", "take": ",", "drop": ".", "end": ")"}
ACTIONS.update({f"repeat{i}": str(i) for i in range(2, 10)})


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.levels = LEVELS[self.family]
        self.steps = self.cleared = 0
        self.runs = []
        self.done = False
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("ROBOTCODER_PATH", "/opt/robotcoder")))
        self._start()

    def _start(self):
        self.stage = self.cleared
        self.level = self.levels[self.stage]
        self.program = ""
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("robot.cjs")), str(self.page), str(self.level)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
            self.start = list(self.state["robot"])
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": [*ACTIONS, "run"]}}

    def success(self):
        return self.cleared == len(self.levels)

    def observe(self):
        size, cost, loops = limits(self.level, self.stage)
        return deepcopy({**self.state, "level": self.level, "program": self.program,
                         "dock": self.start if self.stage else None,
                         "cleared": self.cleared, "maps": len(self.levels),
                         "limits": {"length": size, "ticks": cost, "loops": loops},
                         "done": self.done, "won": self.success()})

    def step(self, action):
        if (type(action) is not str or action not in (*ACTIONS, "run")
                or self.done or self.steps >= self.limit):
            raise ValueError("Invalid instruction or closed episode")
        if action == "run":
            print(self.program, file=self.proc.stdin, flush=True)
            self.state = json.loads(self.proc.stdout.readline())
            cost = self.state["executed"]
            self.runs.append({"level": self.level, "program": self.program, "executed": cost,
                              "start": self.start, "robot": list(self.state["robot"]),
                              "grid": list(self.state["grid"]), "crashed": self.state["error"] is not None})
            if self.state["won"] and fits(self.level, self.stage, self.runs[-1]):
                self.cleared += 1
                self.done = self.success()
                if not self.done:
                    self.close()
                    self._start()
            else:
                self.done = True
        else:
            self.program += ACTIONS[action]
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(int(self.success()), self.done)

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "cleared": self.cleared,
                "runs": deepcopy(self.runs), "queue": "" if self.done else self.program}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.level, self.start, self.program, self.state, self.runs])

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
