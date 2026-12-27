"""One fresh Inkline Town headless session per exam."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from commands import ACTIONS, parse
from metric_rules import YEAR, YEARS, development, progress, target
from runtime_files import validate
from spectator import draw


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.steps = 0
        self.years = []
        self.seed = instance["seed"]
        self.last = ""
        self.history = state_hash([self.family, instance["seed"]])
        folder = Path(os.environ.get("INKLINETOWN_PATH", "/opt/inklinetown")).resolve()
        validate(folder)
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("town.mjs")), str(folder), str(instance["seed"])],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Native town session ended unexpectedly")
        self.state = json.loads(line)

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": ACTIONS, "max_length": 64}}

    def observe(self):
        status = "WIN" if self.success() else "LOSS" if self.state["state"] == "lost" else "PLAY"
        if self.state["state"] == "over" and status != "WIN":
            status = "OVER"
        return deepcopy({**self.state, "status": status, "target": target(min(len(self.years) + 1, YEARS)),
                         "years": self.years, "seed": self.seed, "development": self.score()})

    def score(self):
        return development(self.state, self.years)

    def success(self):
        return self.score() == 1

    def step(self, action):
        if self.success() or self.state["state"] != "playing":
            raise ValueError("Town session has ended")
        before = self.score()
        self.proc.stdin.write(json.dumps(parse(action)) + "\n")
        self.proc.stdin.flush()
        self._receive()
        self.steps += 1
        self.last = action
        self.history = state_hash([self.history, action])
        if self.state["seconds"] % YEAR == 0 and self.state["state"] != "lost":
            self.years.append(progress(self.state))
        return Transition(self.score() - before, self.state["state"] != "playing")

    def metrics(self):
        fields = ("seconds", "state", "reason", "coins", "approval", "rank", "orders",
                  "houses", "census", "made")
        return {"family": self.family, "win": int(self.success()),
                "years": deepcopy(self.years), "development": self.score(),
                **{key: deepcopy(self.state[key]) for key in fields}}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state, self.years])

    def frame(self):
        return draw(self.observe(), self.family, self.steps, self.limit, self.last)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
