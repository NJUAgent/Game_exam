"""Factorio admission and collection on the common game session clock."""
import json
import math
from pathlib import Path
import time

from server import Game


class SessionGame(Game):
    """Stop control synchronously. Run the two factory tests only at collection."""

    stopped = None
    clock_file = Path("/run/session-clock/usage.json")
    accepted_s = None
    ready_at = None

    def sync_clock(self):
        # The monitor starts after the native sim is healthy. Its read-only sample
        # includes time spent thinking before the first API request. Never extend it.
        if self.started is not None:
            return
        try:
            sample = json.loads(self.clock_file.read_bytes())
        except FileNotFoundError:
            return
        stamp, left = sample["t"], sample["time_left_s"]
        if not all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in (stamp, left)):
            raise RuntimeError("Invalid session clock")
        remaining = min(self.wall_clock, stamp + left - time.time())
        self.started = time.monotonic() + remaining - self.wall_clock

    def elapsed(self):
        return 0.0 if self.started is None else max(0.0, time.monotonic() - self.started)

    def check_time(self):
        self.sync_clock()
        if self.elapsed() >= self.wall_clock:
            self.finalize("time_limit")

    def finalize(self, reason):
        # The final admitted step may straddle the deadline. The common
        # contract requires step_limit whenever all 64 actions were consumed.
        if self.final is None and self.steps == self.max_steps:
            reason = "step_limit"
        if self.stopped is None and self.final is None:
            self.stopped = reason
            self.adapter.control_elapsed_s = min(self.wall_clock, self.elapsed())

    def submit(self, body):
        # This is the admission boundary, after parsing and source validation.
        self.sync_clock()
        if self.started is None:
            # A missing sample must never give a late first call another hour.
            self.started = self.ready_at
            self.start()
        self.accepted_s = self.elapsed()
        if self.accepted_s >= self.wall_clock:
            self.finalize("time_limit")
        if self.stopped is not None:
            raise ValueError("Episode closed")
        return super().submit(body)

    def close(self):
        self.check_time()
        self.finalize("agent_finished")
        if self.final is None:
            super().finalize(self.stopped)
        self.adapter.close()
