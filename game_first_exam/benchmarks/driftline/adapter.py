"""Single native lap. Only observe() and the static outline cross the agent boundary."""

import hashlib
import json
import subprocess
from pathlib import Path

from contracts import Transition
from metric_rules import action
from progress import Progress
from vision import png, prepare, view

ROOT = Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        track = instance["family"]
        source = ROOT / "native" / "assets" / "track" / (track + ".json")
        if hashlib.sha256(source.read_bytes()).hexdigest() != instance["track_sha256"]:
            raise ValueError("changed map")
        self.process = subprocess.Popen(
            [
                "node",
                "--no-warnings",
                "--experimental-transform-types",
                "--import",
                "./resolve.mjs",
                "engine.mjs",
                track,
            ],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        try:
            init = json.loads(self.process.stdout.readline())
            self.row, self.road = init["initial"], init["road"]
            self.tiles = prepare(self.road)
            self.camera_state = self.row["state"]
            self.progress = Progress(self.road)
            self.ticks = self.respawns = 0
            self.splits = []
            self.status = "running"
        except Exception:
            self.close()
            raise

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": self.instance["capabilities"],
            "action_schema": {
                "type": "string",
                "pattern": r"\[.*\]",
                "max_length": 256,
            },
            "controls": ["throttle", "brake", "steer", "handbrake", "respawn"],
            "hz": 100,
            "limit": 18000,
        }

    def observe(self):
        return {
            "tick": self.ticks,
            "done": self.status != "running",
            "finished": self.status == "finished",
            "image": png(self.image()),
        }

    def image(self):
        return view(self.tiles, self.camera_state)

    def frame(self):
        return (
            None  # Full-rate evidence exported after racing, never from read methods.
        )

    def step(self, raw):
        if not isinstance(raw, str) or len(raw) > 256:
            raise ValueError("invalid action")
        self.advance([json.loads(raw)])
        return Transition(0.0, self.success())

    def advance(self, actions, sink=None):
        if self.status != "running" or not 1 <= len(actions) <= 1000:
            raise ValueError("inactive or invalid batch")
        for item in actions:
            action(item)
        self.process.stdin.write(json.dumps(actions).encode() + b"\n")
        self.process.stdin.flush()
        rows = json.loads(self.process.stdout.readline())
        if not rows:
            raise RuntimeError("empty native result")
        for a, row in zip(actions, rows):
            self.row = row
            self.ticks += 1
            if self.ticks % 10 == 0 or row["ms"] is not None:
                self.camera_state = row["state"]
            if row["state"]["tick"] != self.ticks + 300:
                raise RuntimeError("tick mismatch")
            if row["passed"] > len(self.splits):
                self.splits.append(self.ticks * 10)
            self.respawns += int(row["respawn"])
            self.progress.update(row)
            if row["ms"] is not None:
                self.status = "finished"
            elif self.ticks >= 18000:
                self.status = "timeout"
            if sink:
                sink(self, a)

    def success(self):
        return self.status == "finished"

    def metrics(self):
        p = self.progress
        return {
            "finished": self.success(),
            "elapsed_ms": self.row["ms"],
            "race_ticks": self.ticks,
            "passed": len(self.splits),
            "splits_ms": self.splits.copy(),
            "respawns": self.respawns,
            "best_mm": p.best,
            "length_mm": p.total,
            "progress": p.best / p.total,
            "medal": self.row["medal"],
            "end_reason": self.status,
            "rank_time_ms": self.ticks * 10 if self.success() else 180000,
        }

    def fingerprint(self):
        return digest([self.instance["family"], self.row, self.metrics()])

    def close(self):
        self.process.stdin.close()
        self.process.stdout.close()
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(timeout=5)
