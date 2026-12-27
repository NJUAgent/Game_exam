from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, score_share
from runtime_files import validate
from spectator import draw

ACTIONS = [(move+turn+button) or "idle" for move in ("", "W", "S")
           for turn in ("", "L", "R") for button in ("", "F")]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = TARGETS[self.family]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("TANKMAZE_PATH", "/opt/tankmaze")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("duel.cjs")), str(self.page), json.dumps(self.level)],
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
        return score_share(self.state) == 1

    def observe(self):
        status = "FINISHED" if self.state["ended"] else "PLAY"
        return deepcopy({**self.state, "status": status, "score_share": score_share(self.state)})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS
                or self.steps >= self.limit or self.state["ended"]):
            raise ValueError("Invalid input or closed episode")
        previous = score_share(self.state)
        print(action, file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(score_share(self.state) - previous, self.state["ended"])

    def metrics(self):
        return {"family": self.family, "win": int(self.success()),
                "score_share": score_share(self.state),
                **{k: self.state[k] for k in ("points", "against", "ended", "mode", "maze", "clock")}}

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
