"""Bridge aim and launch commands to the native Perigee flight loop."""

import copy
import json
import math
import os
from pathlib import Path
import subprocess

from contracts import Transition
from encoding import state_hash
from instance_schema import CHALLENGES, OUTCOMES, PREVIEWS, SHOTS, TICKS
from metric_rules import flight_score


HERE = Path(__file__).resolve().parent
COMPONENT = r"-?[0-9]{1,3}(?:\.[0-9]{1,6})?"
ACTION = f"(?:PREVIEW|LAUNCH) {COMPONENT} {COMPONENT}"


class Adapter:
    def __init__(self, instance, assets):
        self.instance = instance
        self.native = os.environ.get("PERIGEE_NATIVE", "/srv/native")
        replay = os.environ.get("PERIGEE_REPLAY")
        self.replay = Path(replay) if replay else None
        self.replay_candidate = self.replay.with_suffix(".tmp") if self.replay else None
        self.max_speed, self.preview_grid, self.goal_radius = CHALLENGES[instance["family"]]
        self.previews_used = 0
        self.flights = []
        self.layout = self.engine("layout")
        self.score = 0
        self.status = "Ready"
        self.preview = None
        self.last_flight = None

    def engine(self, mode, velocity=None):
        result = subprocess.run(
            ["node", str(HERE / "flight.mjs"), self.native, self.instance["family"], mode,
             str(TICKS), str(self.replay_candidate or ""), str(self.preview_grid), str(len(self.flights) + 1)],
            input=json.dumps(velocity), capture_output=True, encoding="utf-8", timeout=10, check=True,
        )
        return json.loads(result.stdout)

    def spec(self):
        return {
            "adapter_version": self.instance["adapter_version"],
            "capabilities": self.instance["capabilities"],
            "action_schema": {"type": "string", "pattern": ACTION, "max_length": 31},
        }

    def observe(self):
        return {**copy.deepcopy(self.layout), "status": self.status, "proximity_score": self.score,
                "max_speed": self.max_speed, "max_flight_ticks": TICKS,
                "preview": copy.deepcopy(self.preview), "preview_grid": self.preview_grid,
                "previews_remaining": PREVIEWS - self.previews_used,
                "shots": len(self.flights), "shots_remaining": SHOTS - len(self.flights),
                "last_flight": copy.deepcopy(self.last_flight)}

    def step(self, action):
        command, x, y = action.split()
        vx, vy = float(x), float(y)
        velocity = {"x": vx, "y": vy}
        over_speed = math.hypot(vx, vy) > self.max_speed
        if command == "PREVIEW" and self.previews_used == PREVIEWS:
            self.status, self.preview = "Preview limit", None
            return Transition(0)
        if command == "PREVIEW":
            self.previews_used += 1
            self.preview = None if over_speed else self.engine("preview", velocity)
            self.status = "Over speed limit" if over_speed else "Preview"
            return Transition(0)
        if over_speed:
            self.status = "Over speed limit"
            return Transition(0)

        self.preview = None
        self.last_flight = self.engine("launch", velocity)
        flight = {k: self.last_flight[k] for k in ("status", "flight_ticks", "closest_distance")}
        self.status = flight["status"]
        self.flights.append(flight)
        score = flight_score(flight, self.goal_radius)
        if self.replay_candidate:
            if len(self.flights) == 1 or score > self.score:
                self.replay_candidate.replace(self.replay)
            else:
                self.replay_candidate.unlink()
        self.score = max(self.score, score)
        last = len(self.flights) == SHOTS
        won = self.success()
        return Transition(int(won), won or (last and self.status in OUTCOMES),
                          last and self.status == "Flight limit")

    def success(self):
        return bool(self.flights and self.flights[-1]["status"] == "Goal reached")

    def metrics(self):
        return {"flights": copy.deepcopy(self.flights), "par": self.layout["par"],
                "proximity_score": self.score, "previews_used": self.previews_used}

    def fingerprint(self):
        return state_hash([self.observe(), self.metrics()])

    def frame(self):
        return None  # The native Canvas renderer plays back the recorded trajectory in HTML.

    def close(self):
        pass
