"""Action-stepped bridge to the Sails release worker."""
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from instance_schema import SCENARIOS
from metric_rules import qualifies
from runtime_files import validate
from spectator import draw


ACTION = r"(?:idle:1800|(?:idle|[wasdeq]{1,6}):(?:[1-9]|[1-9][0-9]|[12][0-9]{2}|300))"


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.seed = instance["seed"]
        if (self.seed, self.limit) != SCENARIOS[self.family]:
            raise ValueError("Unexpected voyage seed or budget")
        self.steps = 0
        self.history = state_hash([self.family, self.seed])
        self.events = []
        page = validate(Path(os.environ.get("SAILS_PATH", "/opt/sails")))
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("market.cjs")), str(page), str(self.seed)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self._read()
        except Exception:
            self.close()
            raise

    def _read(self):
        packet = json.loads(self.proc.stdout.readline())
        self.state = packet["state"]
        self.image = packet["frame"]
        return packet["receipt"]

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION}}

    def success(self):
        return qualifies(self.state, self.family)

    def observe(self):
        return deepcopy(self.state)

    def step(self, action):
        if (type(action) is not str or not re.fullmatch(ACTION, action)
                or self.steps >= self.limit or self.success() or self.state["debt"] is not None):
            raise ValueError("Invalid keystroke or closed voyage")
        previous = self.state
        print(action, file=self.proc.stdin, flush=True)
        receipt = self._read()
        self.steps += 1
        if receipt:
            self.events.append({"step": self.steps, "trade": receipt})
        elif any(previous[key] != self.state[key] for key in ("cash", "cargo")):
            # Random encounters also change the hold or take money.
            self.events.append({"step": self.steps, "encounter": {
                "cash": self.state["cash"], "cargo": self.state["cargo"]}})
        self.history = state_hash([self.history, action])
        won = self.success()
        return Transition(int(won), policy_stop=won or self.state["debt"] is not None)

    def metrics(self):
        keys = ("cash", "cargo", "frames", "remaining", "visits", "islands", "bought", "sold", "debt")
        result = {key: self.state[key] for key in keys}
        result.update(family=self.family, win=int(self.success()), events=self.events)
        return deepcopy(result)

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state])

    def frame(self):
        return draw(self.image)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
