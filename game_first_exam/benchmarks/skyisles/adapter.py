"""Run the pinned Sky Isles simulation using one synchronous decision at a time."""

import copy
import json
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import GOALS, OUTER, performance
from spectator import draw

ENGINE = Path(__file__).with_name("engine.mjs")
HEADINGS = "wait N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()
ACTIONS = [h + button for h in HEADINGS for button in ("", "+jump", "+hold")] + ["ring"]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.goal = GOALS[self.family]
        self.steps = 0
        self.notes = []
        self.visits = []
        self.best = 0
        self.proc = subprocess.Popen(["node", str(ENGINE)], text=True, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
            self.chart = self.state.pop("map")
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        obs = self.state["observation"]
        return copy.deepcopy({**self.chart, **obs, "best_progress": self.best,
                              "visited": [v["name"] for v in self.visits], "target": self.goal,
                              "performance": self.score(),
                              "status": "WIN" if self.success() else "FINISH" if obs["bonus"] else "PLAY"})

    def score(self):
        return performance(self.family, len(self.visits), self.best, self.state["observation"]["bonus"])

    def success(self):
        return self.score() == 1

    def step(self, action):
        if self.state["observation"]["bonus"] or self.steps >= self.limit or action not in ACTIONS:
            raise ValueError("Invalid command or episode complete")
        before = self.score()
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self.state = json.loads(self.proc.stdout.readline())
        self.steps += 1
        if self.state["lastRing"]:
            self.notes.append({"step": self.steps, **self.state["lastRing"]})
        obs = self.state["observation"]
        self.best = max(self.best, obs["progress"])
        if obs["island"] in OUTER and all(v["name"] != obs["island"] for v in self.visits):
            self.visits.append({"step": self.steps, "name": obs["island"], "position": obs["position"]})
        return Transition(self.score() - before, obs["bonus"])

    def metrics(self):
        obs = self.state["observation"]
        return copy.deepcopy({"family": self.family, "notes": self.notes, "ticks": self.state["ticks"],
                              "best_progress": self.best, "visits": self.visits, "performance": self.score(),
                              "crossing": self.state["crossing"], "win": int(self.success()),
                              **{k: obs[k] for k in ("position", "island", "progress", "open", "bonus", "falls")}})

    def fingerprint(self):
        return state_hash([self.family, self.steps, self.chart, self.state, self.notes, self.visits, self.best])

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
