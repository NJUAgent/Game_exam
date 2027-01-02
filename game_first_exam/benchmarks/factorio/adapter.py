"""Mediate one native FLE episode. The REPL runs only in the engine container."""
from base64 import b64decode
import hashlib
from io import BytesIO
import json
import math
import os
import sys
import time
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from fle_client import request
from repl_source import validate_source
from metric_rules import assessment, diagnostics, judge_items, measured_windows, throughput


class ObservationUnavailable(RuntimeError):
    """A failed read cannot invalidate an action that was already committed."""


def native(command, payload=None):
    readonly = command in ("observe", "system-prompt")
    for attempt in range(3 if readonly else 1):
        try:
            return request("/native/fle_bridge.sock", command, payload, timeout=15 if readonly else 360)
        except (OSError, HTTPException, ValueError) as error:
            if not readonly:
                raise RuntimeError(f"FLE bridge {command} failed: {error}") from error
            if attempt == 2 or (isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError)):
                raise ObservationUnavailable(f"FLE {command} temporarily unavailable") from error
            time.sleep(0.2 * (attempt + 1))


def opening_fingerprint(observation):
    initial = {
        "entities": [{key: entity[key] for key in ("name", "position", "direction") if key in entity}
                     for entity in observation["entities"]],
        "inventory": observation["inventory"],
        "character_positions": observation["character_positions"],
    }
    for field, values in initial.items():
        initial[field] = sorted(values, key=lambda value: json.dumps(value, sort_keys=True))
    return hashlib.sha256(json.dumps(initial, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class Episode:
    def __init__(self, call, evidence, *, task_key, action_limit, recorder=None):
        self.task_key = task_key
        self.action_limit = action_limit
        self.call = call
        self.evidence = evidence
        self.steps = []
        self.control_elapsed_s = None
        self.variables = set()
        self.last_reply = None
        self.sealed = False
        self.factory_test = None
        self.fault = None
        self.recorder = recorder
        call("reset", {})
        self.prompt = call("system-prompt")["system_prompt"]
        self.initial = call("observe")
        self.initial_state_sha256 = opening_fingerprint(self.initial)
        self.save()
        self.record_frame()

    def record_frame(self):
        if self.recorder is None or self.recorder.error:
            return
        try:
            import numpy as np
            from PIL import Image, ImageOps

            payload = self.call("screenshot", {})["base64"]
            prefix = "data:image/png;base64,"
            if not payload.startswith(prefix):
                raise ValueError("Expected a PNG from the FLE screenshot endpoint")
            with Image.open(BytesIO(b64decode(payload[len(prefix):], validate=True)), formats=["PNG"]) as image:
                # The native renderer can change the viewport dimensions as the factory grows.
                frame = ImageOps.pad(image.convert("RGB"), (1024, 1024), color="black")
                self.recorder.frame(np.asarray(frame))
        except Exception as error:
            self.recorder.error = f"{type(error).__name__}: {error}"

    def save(self):
        data = {"task": self.task_key, "sealed": self.sealed, "fault": self.fault,
                "initial_state_sha256": self.initial_state_sha256, "steps": self.steps,
                "factory_test": self.factory_test, "control_elapsed_s": self.control_elapsed_s}
        tmp = self.evidence.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        tmp.replace(self.evidence)

    def status(self):
        done = self.sealed or self.fault is not None or len(self.steps) == self.action_limit
        return {"steps": len(self.steps), "step": len(self.steps), "next_step": None if done else len(self.steps) + 1,
                "done": done, "fault": self.fault}

    def execute(self, number, code):
        if type(number) is not int or not isinstance(code, str):
            raise ValueError("Expected an integer step number and Python source text")
        digest = hashlib.sha256(code.encode()).hexdigest()
        if self.steps and number == len(self.steps) and digest == self.steps[-1]["code_sha256"]:
            return {**self.last_reply, **self.status()}
        if number != self.status()["next_step"]:
            raise ValueError("Episode closed or unexpected step number. Check status.")
        assigned = validate_source(code, self.variables)
        return self.apply_source(number, code, digest, assigned)

    def apply_source(self, number, code, digest, assigned):
        result = self.call("execute", {"agent_idx": 0, "code": code})
        completed = self.game.elapsed() if hasattr(self, "game") else None
        self.variables.update(assigned)
        step = {"number": number, "code_sha256": digest, "code": code}
        if completed is not None:
            step.update(accepted_s=self.game.accepted_s, completed_s=completed)
        for key in ("reward", "production_score", "automated_production_score"):
            value = result[key]
            if type(value) not in (float, int) or not math.isfinite(value):
                raise RuntimeError(f"Invalid native {key}")
            step[key] = value
        for key in ("terminated", "truncated", "error_occurred"):
            if type(result[key]) is not bool:
                raise RuntimeError(f"Invalid native {key}")
            step[key] = result[key]
        try:
            step["windows"] = measured_windows(result["windows"], self.task_key)
            throughput([step])
            diagnostics([step], self.task_key)
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise RuntimeError("Invalid FLE holdout evidence") from exc
        self.steps.append(step)
        self.save()
        # Rollback snapshots are private to the upstream bridge.
        self.last_reply = {k: v for k, v in result.items() if k not in ("game_state_raw", "windows")}
        # The upstream quota signal is a milestone. Continue improving the same factory.
        self.last_reply["native_goal"] = self.last_reply["terminated"]
        self.last_reply["terminated"] = False
        self.last_reply.update(self.status())
        self.record_frame()
        return self.last_reply

    def dispatch(self, method, path, payload):
        if (method, path) == ("GET", "/status"):
            return self.status()
        if self.fault:
            raise RuntimeError(self.fault)
        if (method, path) == ("GET", "/spec"):
            return {"protocol": "game-standard/2.2", "reset_budget": 0,
                    "timing": "action-stepped", "observation_profile": "lab-play-text",
                    "max_steps": self.action_limit, "execution_timeout_s": 120, "actions": "Submit FLE Python source.",
                    "system_prompt": self.prompt}
        if (method, path) == ("GET", "/prompt"):
            return {"system_prompt": self.prompt}
        if (method, path) == ("GET", "/observe"):
            if self.status()["done"]:
                return {**self.status(), "observation": {}}
            observation = self.call("observe") if self.steps else self.initial
            return {**self.status(), "observation": observation}
        if (method, path) == ("POST", "/submit"):
            expected = payload.get("expected_step")
            if type(expected) is not int or expected < 0:
                raise ValueError("Pass the current step as expected_step")
            return self.execute(expected + 1, payload.get("action"))
        if (method, path) == ("POST", "/step"):
            return self.execute(payload.get("number"), payload.get("code"))
        raise ValueError("Unknown operation")

    def seal(self):
        if self.fault is None:
            self.sealed = True
            self.save()
        if self.recorder is not None:
            try:
                self.recorder.close()
            except OSError as error:
                print(f"Could not save Factorio recording metadata: {error}", file=sys.stderr, flush=True)
            self.recorder = None
        if self.fault:
            raise RuntimeError(self.fault)
        return self.status()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def dispatch(self, episode, payload):
        if getattr(self.server, "collecting", lambda: False)():
            raise ValueError("Collection has started")
        return episode.dispatch(self.command, self.path, payload)

    def handle_request(self):
        episode = self.server.episode
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 <= length <= 1024 * 1024:
                raise ValueError("Request exceeds the 1 MiB transport limit")
            payload = json.loads(self.rfile.read(length)) if length else {}
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            result = self.dispatch(episode, payload)
            status = 200
        except ObservationUnavailable as error:
            status, result = 503, {"error": str(error), "retryable": True}
        except ValueError as error:
            status, result = 400, {"error": str(error)}
        except Exception as error:
            # The engine could already have applied an action. Never retry that step.
            if episode.fault is None:
                episode.fault = f"Native environment failure ({type(error).__name__}): {error}"
                episode.save()
                if hasattr(episode, "game"):
                    episode.game.fault(error, "native")
            status, result = 503, {"error": episode.fault}
        body = json.dumps(result).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionError, TimeoutError):
            # The client can safely fetch the cached reply with its original step and code.
            return

    do_GET = do_POST = handle_request
    timeout = 15


class Adapter(Episode):
    """Use the public FLE contract while the standard game records each native action."""

    def __init__(self, instance, assets):
        from factory_video import Recorder
        cfg = instance["native"]
        super().__init__(native, Path(assets) / "episode.json", task_key=cfg["task_key"],
                         action_limit=cfg["action_limit"], recorder=Recorder("/data"))

        research = json.dumps(self.initial["research"], sort_keys=True, separators=(",", ":"), allow_nan=False)
        if hashlib.sha256(research.encode()).hexdigest() != cfg["research_sha256"]:
            raise ValueError("Frozen FLE technology tree mismatch")

    def status(self):
        state = super().status()
        if hasattr(self, "game"):
            game = self.game
            game.check_time()
            state.update(time_left_s=max(0.0, game.wall_clock - game.elapsed()),
                         steps_remaining=self.action_limit - len(self.steps))
            if game.stopped or game.final:
                state.update(done=True, next_step=None, reason=game.stopped or game.final["reason"])
        return state

    def spec(self):
        from config_schema import ADAPTER_VERSION
        from instance_schema import CAPABILITIES
        # The FLE source may exceed the common action length. Store its hash in the standard
        # log and the complete source with the native result in the private episode log.
        return {"adapter_version": ADAPTER_VERSION, "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "pattern": "[0-9a-f]{64}", "max_length": 64}}

    def observe(self):
        return self.status()

    def fingerprint(self):
        if not self.steps:
            return self.initial_state_sha256
        from server import digest
        return digest([self.initial_state_sha256, self.steps])

    def execute(self, number, code):
        if type(number) is not int or not isinstance(code, str):
            raise ValueError("Expected an integer step number and Python source text")
        digest = hashlib.sha256(code.encode()).hexdigest()
        if self.steps and number == len(self.steps) and digest == self.steps[-1]["code_sha256"]:
            return {**self.last_reply, **self.status()}
        if number != self.status()["next_step"]:
            raise ValueError("Episode closed or unexpected step number. Check status.")
        self.pending = code, validate_source(code, self.variables)
        try:
            self.game.submit({"action": digest, "expected_step": number - 1, "request_id": f"fle-{number}"})
        finally:
            self.pending = None
        return {**self.last_reply, **self.status()}

    def step(self, action):
        from contracts import Transition
        (code, assigned), self.pending = self.pending, None
        if action != hashlib.sha256(code.encode()).hexdigest():
            raise RuntimeError("FLE action digest mismatch")
        result = self.apply_source(len(self.steps) + 1, code, action, assigned)
        return Transition(result["reward"], result["terminated"], result["truncated"])

    def success(self):
        return self.metrics()["exam_score"] == 100

    def frame(self):
        # Episode already sends the native screenshot to its asynchronous encoder.
        return None

    def metrics(self):
        if self.factory_test is None:
            try:
                trial = self.call("factory-test", {"items": judge_items(self.task_key)})
                assessment(self.steps, trial, self.task_key)
                self.factory_test = trial
                self.save()
            except Exception as exc:
                self.fault = f"Factory test failed ({type(exc).__name__}): {exc}"
                self.save()
                raise
        return assessment(self.steps, self.factory_test, self.task_key)

    def close(self):
        try:
            self.seal()
        except RuntimeError:
            if not self.fault:
                raise


def serve():
    import signal
    from session_clock import SessionGame
    from http.server import HTTPServer

    path = Path("/data")
    instance = json.loads(Path("/srv/instance.json").read_text())
    game = SessionGame.open(Adapter, instance, Path("/evidence"), path,
                            wall_clock=float(os.environ["RCB_WALL_CLOCK_S"]))
    if game.final is not None:
        raise RuntimeError("Cannot initialize frozen FLE factory")
    collecting = False

    def stop(*_):
        nonlocal collecting
        collecting = True

    game.ready_at = time.monotonic()
    game.adapter.game = game
    signal.signal(signal.SIGUSR1, stop)
    (path / "server.pid").write_text(str(os.getpid()))
    try:
        with HTTPServer(("0.0.0.0", 8000), Handler) as server:
            server.timeout = 0.05
            server.episode = game.adapter
            server.collecting = lambda: collecting
            while not collecting:
                server.handle_request()
    finally:
        game.close()
    # A recorded engine failure must reach the verifier too. Otherwise collection
    # waits until timeout and a confirmed infrastructure failure loses its evidence.
    (path / "collection.ready").touch()
    while True:
        signal.pause()


if __name__ == "__main__":
    serve()
