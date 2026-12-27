"""Submarine key holds against one deterministic, native 404 Mission scene."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw

ACTIONS = ["wait"] + [prefix + key for prefix in ("", "space+") for key in ("up", "down", "left", "right")]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.seed = instance["seed"]
        self.limit = instance["max_steps"]
        self.tick = 0
        self.proc = subprocess.Popen(["node", str(Path(__file__).with_name("engine.cjs"))],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.state = self._request(seed=self.seed)
            self.terrain = self.state.pop("terrain")
            self.mines = self.state.pop("mines")
            self.total = len(self.state["cards"])
            self.map_hash = state_hash([self.terrain, self.mines])
        except BaseException:
            self.close()
            raise

    def _request(self, **message):
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": ACTIONS.copy()}}

    def observe(self):
        data = deepcopy(self.state)
        x, y = (data["x"] + 20) // 40, (data["y"] + 20) // 40
        rows = [list(row) for row in self.terrain]
        for point in self.mines:
            rows[point[1] // 40][point[0] // 40] = "X"
        for key, symbol in [("timers", "O"), ("engines", "E")]:
            for px, py in data.pop(key):
                rows[py // 40][px // 40] = symbol
        data["sonar"] = ["".join(row[x - 9:x + 10]) for row in rows[y - 7:y + 8]]
        data["origin"] = [40 * (x - 9), 40 * (y - 7)]
        data["total"] = self.total
        data["moves_left"] = self.limit - self.tick
        return data

    def step(self, action):
        if self.state["outcome"] != "active" or action not in ACTIONS:
            raise ValueError("Invalid control")
        before = self.metrics()["recovery"]
        self.state = self._request(action=action)
        self.tick += 1
        return Transition(self.metrics()["recovery"] - before, self.state["outcome"] != "active")

    def metrics(self):
        n = self.total - len(self.state["cards"])
        return {"family": self.family, "win": int(self.success()), "tick": self.tick,
                "collected": n, "target": self.total, "frames": self.state["frame"],
                "outcome": self.state["outcome"], "oxygen": self.state["oxygen"],
                "recovery": 1.0 if self.success() else n / (2 * self.total)}

    def success(self):
        return self.state["outcome"] == "won"

    def frame(self):
        return draw(self.observe())

    def fingerprint(self):
        return state_hash([self.family, self.seed, self.map_hash, self.tick, self.state])

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
