"""Single native lap. Only observe() and the static outline cross the agent boundary."""

import hashlib
import json
import subprocess
import time
from pathlib import Path

from contracts import Transition
from metric_rules import action
from native_screen import Screen, ScreenError
from progress import Progress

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
        self.screen = self.cached = None
        self.pending = []
        self.render_seconds = 0.0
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
            "image": self._observation(rgb=False),
        }

    def image(self):
        return self._observation(rgb=True)

    def _observation(self, *, rgb):
        begin = time.monotonic()
        try:
            if self.cached is None:
                if self.screen is None:
                    self.screen = Screen(self.instance["family"])
                self.cached = self.screen.image(self.pending, self.row["state"])
                self.pending.clear()
            return self.cached.rgb() if rgb else self.cached.encoded
        except Exception as exc:
            raise ScreenError("native observation failed") from exc
        finally:
            self.render_seconds += time.monotonic() - begin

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
            self.pending.append(a.copy())
            self.cached = None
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
        if self.screen is not None:
            self.screen.close()
            self.screen = None
