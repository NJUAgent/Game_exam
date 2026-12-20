from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import STARTING_TABLE, defeated, score
from runtime_files import validate
from spectator import draw

ACTIONS = ['idle', 'left', 'right', 'both', 'launch', 'pick0', 'pick1', 'pick2']


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = STARTING_TABLE[self.family]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("TECHNITILT_PATH", "/opt/technitilt")))
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("table.cjs")), str(self.page), str(self.level)],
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
        return score(self.state) == 1

    def observe(self):
        status = {"win": "WIN", "lose": "LOSS"}.get(self.state["phase"], "PLAY")
        return deepcopy({**self.state, "status": status})

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS
                or self.steps >= self.limit or self.state["phase"] in ("win", "lose")):
            raise ValueError("Invalid control or closed episode")
        previous = score(self.state)
        print(ACTIONS.index(action), file=self.proc.stdin, flush=True)
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(score(self.state) - previous, self.state["phase"] in ("win", "lose"))

    def metrics(self):
        return {"family": self.family, "win": int(self.success()),
                "pinball_score": score(self.state), "bosses_defeated": defeated(self.state),
                **{k: self.state[k] for k in ("points", "coreBalls", "hp", "rank", "phase")}}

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
