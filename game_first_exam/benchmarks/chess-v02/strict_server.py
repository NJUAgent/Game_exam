"""Use the existing GameClient service with a trusted v0.2 step-admission clock."""
import json
import time

import server
from clock import monitor_deadline, TRACE, WALL_SECONDS
from stockfish_policy import close_trusted_engine


class StrictGame(server.Game):
    def _setup(self, instance, output, wall_clock):
        if wall_clock != WALL_SECONDS:
            raise ValueError("v0.2 Chess requires the fixed service wall clock")
        self.cutoff = None
        self.pending_request = None
        super()._setup(instance, output, wall_clock)

    def deadline(self):
        if self.cutoff is None:
            try:
                self.cutoff = monitor_deadline()
            except (OSError, ValueError, KeyError, TypeError):
                return None
        return self.cutoff

    def log_clock(self, event, at, **fields):
        with (self.output / TRACE).open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(dict(event=event, at_ns=at, deadline_ns=self.cutoff, **fields)) + "\n")

    def check_time(self):
        cutoff = self.deadline()
        if self.final is None and cutoff is not None and time.time_ns() >= cutoff:
            self.finalize("time_limit")

    def start(self):
        cutoff = self.deadline()
        if self.pending_request is not None:
            at = time.time_ns()
            if cutoff is None or at < cutoff - WALL_SECONDS * 10**9:
                raise ValueError("trusted Chess clock is not ready")
            if at >= cutoff:
                self.finalize("time_limit")
                raise ValueError("Chess decision time limit exceeded")
            self.log_clock("accepted", at, step=self.steps + 1, request_id=self.pending_request)
            self.pending_request = None
        if cutoff is not None:
            super().start()

    def submit(self, body):
        # Shared Game calls start() after validating ID and current step and immediately before stepping.
        self.pending_request = body.get("request_id") if isinstance(body, dict) else None
        try:
            return super().submit(body)
        finally:
            self.pending_request = None

    def observe(self):
        result = super().observe()
        cutoff = self.deadline()
        result["time_left_s"] = max(0, (cutoff - time.time_ns()) / 10**9) if cutoff is not None else 0
        return result

    def finalize(self, reason):
        if self.final is not None:
            return
        cutoff = self.deadline()
        if cutoff is None:
            self.fault(RuntimeError("trusted Chess clock unavailable"), "time")
            return
        at = time.time_ns()
        if reason == "agent_finished" and at >= cutoff:
            reason = "time_limit"
        self.log_clock("sealed", at)
        super().finalize(reason)


    def close(self):
        try:
            super().close()
        finally:
            close_trusted_engine()


if __name__ == "__main__":
    server.Game = StrictGame
    server.main()
