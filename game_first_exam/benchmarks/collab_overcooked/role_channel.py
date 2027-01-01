"""Serve one role's current native prompt and deliver its program's response."""
import json
from pathlib import Path
from select import select
from socketserver import BaseRequestHandler, UnixStreamServer
from threading import Condition, Thread
from time import monotonic

from wire import receive, send

# Both Codex seats use this profile. The frozen tasks check it against their limits.json.
ROLE_CAPS = {"cpus": 1.0, "memory_gb": 1.0, "pids": 128}


class KitchenCutoff(Exception):
    """Stop before committing a partial joint action."""


class KitchenProgress:
    """One deadline and one count of committed joint actions for both seats."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.deadline = monotonic() + seconds
        self.collect = Path("/status/collect")
        self.steps = 0

    def remaining(self):
        return max(0.0, self.deadline - monotonic())

    def check(self):
        if not self.remaining():
            raise KitchenCutoff("time_limit")
        if self.collect.exists():
            raise KitchenCutoff("collected")

    def wait_readable(self, sock, *, timeout=None):
        # Similarity inference can still be in flight when Harbor collects.
        until = None if timeout is None else monotonic() + timeout
        while True:
            self.check()
            interval = min(0.25, self.remaining())
            if until is not None:
                interval = min(interval, until - monotonic())
                if interval <= 0:
                    raise TimeoutError("Similarity service did not respond")
            if select([sock], [], [], interval)[0]:
                return


class RoleServer(UnixStreamServer):
    def service_actions(self):
        # Called even when neither program polls its socket.
        self.channel.publish_clock()


class Request(BaseRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        with self.request.makefile("rwb") as stream:
            try:
                value = self.server.channel.dispatch(receive(stream))
                send(stream, {"value": value})
            except (ValueError, AttributeError) as exc:
                send(stream, {"error": str(exc)})


class RoleChannel:
    def __init__(self, role, directory, progress):
        self.role = role
        self.progress = progress
        self.changed = Condition()
        self.pending = None
        self.last_action = None
        self.instructions = None
        self.step = 0
        self.done = False
        self.finished = Path(f"/status/{role.lower()}-finished")
        self.usage = directory / "usage.json"
        self.next_update = 0
        self.publish_clock()
        socket = directory / "game.sock"
        socket.unlink(missing_ok=True)
        self.server = RoleServer(str(socket), Request)
        self.server.channel = self
        socket.chmod(0o666)
        Thread(target=self.server.serve_forever, daemon=True).start()

    def publish_clock(self):
        # Only the simulator can write /role. Never expose the coordinator's monitor volume.
        with self.changed:
            now = monotonic()
            if now < self.next_update:
                return
            status = self.status()
            value = {"source": "kitchen", "measured": False, "caps": ROLE_CAPS,
                     "time_limit_s": self.progress.seconds, "time_left_s": status["time_left_s"],
                     "kitchen_steps": status["kitchen_steps"], "done": status["done"]}
            tmp = self.usage.with_suffix(".tmp")
            tmp.write_text(json.dumps(value))
            tmp.replace(self.usage)
            self.next_update = float("inf") if status["done"] else now + 0.5

    def status(self):
        remaining = self.progress.remaining()
        done = self.done or remaining == 0 or self.progress.collect.exists()
        return {"step": self.step, "kitchen_steps": self.progress.steps,
                "time_left_s": 0.0 if done else remaining, "done": done,
                "ready": not done and self.pending is not None}

    def dispatch(self, item):
        with self.changed:
            operation = item.get("op")
            if operation == "spec":
                return {"role": self.role, "reset_budget": 0, "instructions": self.instructions}
            if operation == "status":
                return self.status()
            if operation == "observe":
                status = self.status()
                return {**status, "observation": self.pending if status["ready"] else None}
            if operation != "submit":
                raise ValueError("Unknown operation")
            step = item.get("expected_step")
            action, message = item.get("action"), item.get("message")
            if type(step) is not int or any(not isinstance(text, str) or len(text) > 4096
                                           or len(text.splitlines()) != 1 for text in (action, message)):
                raise ValueError("Pass the current step and one line each for the native plan and message")
            if (step, action, message) == self.last_action:
                return self.status()
            if not self.status()["ready"] or step != self.step:
                raise ValueError("No pending decision at that step. Call observe().")
            self.last_action = (step, action, message)
            self.pending = None
            self.step += 1
            self.changed.notify()
            return self.status()

    def plan(self, head, observation):
        with self.changed:
            self.instructions = head[0]["content"]
            step = self.step
            self.pending = observation
            try:
                while self.step == step and not self.done and not self.finished.exists():
                    self.progress.check()
                    self.changed.wait(min(0.25, self.progress.remaining()))
                self.progress.check()
                if self.done:
                    raise KitchenCutoff("collected")
            finally:
                self.pending = None
            if self.step != step:
                _, action, message = self.last_action
            else:
                action, message = "wait(1)", "[NOTHING]"
            return (f"{self.role} analysis: Current kitchen decision.\n"
                    f"{self.role} plan: {action}\n{self.role} say: {message}"), 0, None

    def finish(self):
        with self.changed:
            self.done = True
            self.pending = None
            self.changed.notify_all()
            self.next_update = 0
            self.publish_clock()
