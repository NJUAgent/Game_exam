"""One isolated native Mini Golf Mania session per standard exam."""

from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import EXAMS, score
from runtime_files import validate
from spectator import draw

HOST = Path(__file__).with_name("course.mjs")
PATTERN = r"(?:wait|putt (?:[0-9]|[1-9][0-9]|[12][0-9]{2}|3[0-5][0-9]) (?:[6-9]|[1-9][0-9]|100))"


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.course, par, self.cap, cup = EXAMS[self.family]
        self.steps = 0
        self.shots = []
        self.trail = []
        self.history = state_hash([self.family, instance["seed"]])
        root = Path(os.environ.get("MINIGOLFMANIA_PATH", "/opt/minigolfmania")).resolve()
        validate(root)
        self.proc = subprocess.Popen(
            ["node", HOST, root, str(self.course), str(instance["seed"])],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.state = self._read()
            self.course_map = self.state.pop("map")
            if self.course_map["cup"] != cup or self.course_map["par"] != par:
                raise ValueError("Unknown golf course")
        except Exception:
            self.close()
            raise

    def _read(self):
        state = json.loads(self.proc.stdout.readline())
        if (state["mode"] == "in_hole") != (state["sink"] is not None):
            raise ValueError("Native ball and cup events disagree")
        return state

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": PATTERN, "max_length": 12}}

    def _score(self):
        return score(self.state["sink"] is not None, self.state["strokes"], self.course_map["par"])

    def success(self):
        return self._score() == 1

    def _done(self):
        return self.state["sink"] is not None or (
            self.state["strokes"] >= self.cap and self.state["mode"] == "aiming")

    def observe(self):
        status = "SUNK" if self.state["sink"] else "LOSS" if self._done() else "PLAY"
        return deepcopy({**self.state, "map": self.course_map, "stroke_limit": self.cap,
                         "score": self._score(), "status": status})

    def step(self, action):
        if (not isinstance(action, str) or re.fullmatch(PATTERN, action) is None
                or self._done() or self.steps >= self.limit):
            raise ValueError("Invalid shot syntax or closed hole")
        before = self.state
        self.proc.stdin.write(json.dumps(action) + "\n")
        self.proc.stdin.flush()
        self.state = self._read()
        if before["mode"] == "aiming" and action.startswith("putt "):
            shot = self.state["lastShot"]
            self.shots.append([shot["frame"], shot["angle"], shot["power"]])
            self.trail = [before["ball"]]
        if self.state["strokes"] != len(self.shots):
            raise ValueError("Native stroke count mismatch")
        self.trail.extend(self.state["trace"])
        if len(self.state["hazards"]) != len(before["hazards"]):
            self.trail = []
        self.steps += 1
        self.history = state_hash([self.history, action])
        return Transition(self._score(), self._done())

    def metrics(self):
        fields = ("ball", "frames", "strokes", "mode", "sink", "hazards")
        return deepcopy({"family": self.family, "win": int(self.success()), "score": self._score(), "course": self.course,
                         "stroke_limit": self.cap, "shots": self.shots, "cup": self.course_map["cup"],
                         "par": self.course_map["par"], **{k: self.state[k] for k in fields}})

    def fingerprint(self):
        return state_hash([self.history, self.course_map, self.state, self.shots])

    def frame(self):
        return draw(self.observe(), self.steps, self.limit, self.trail)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
