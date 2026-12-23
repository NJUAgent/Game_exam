"""Persistent offline Node worker around the native Screeps engine."""
from contextlib import suppress
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Empty, Queue
import secrets
import signal
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, CHECK_TICK, ISSUE_TICK, ROOMS, assignment, objective

FRAME_PREFIX = "GAME_EXAM "


class Adapter:
    def __init__(self, instance, assets=None):
        validate_instance(instance)
        self._room = instance["env_id"]
        layout = ROOMS[self._room]
        ticket = os.environ.get("SCREEPS_SESSION")
        practice = secrets.choice((1, 2, 3)) if not ticket and self._room in ISSUE_TICK else 0
        self._digest, self._round, self._goal = assignment(self._room, ticket, practice)
        layout = dict(layout, checkTick=CHECK_TICK, order=self._goal if self._goal["id"] else None)
        choices = ("wait", "to-source", "harvest", "to-spawn", "deposit", "to-controller", "upgrade")
        if layout["work"]:
            choices += ("to-shared", "harvest-shared", "to-site", "build")
        self._actions = [f"{spawn} {a} {b}" for spawn in ("wait", "spawn-A", "spawn-B")
                         for a in choices for b in choices]
        source = Path(__file__).with_name("team.js").read_bytes().replace(b"\r\n", b"\n")
        if not source or len(source) > 256 * 1024 or sha256(source).hexdigest() != instance["bot_sha256"]:
            raise ValueError("Screeps bot size or digest mismatch")
        source.decode("utf-8")
        self._temp = TemporaryDirectory(prefix="screeps-")
        self._child = None
        self._reader = None
        self._frames = Queue()
        self._closed = False
        try:
            path = Path(self._temp.name)
            bot = path / "main.js"
            bot.write_bytes(source)
            # The worker's private storage uses an ephemeral port in this container.
            with socket.socket() as port:
                port.bind(("127.0.0.1", 0))
                number = port.getsockname()[1]
            self._child = subprocess.Popen(
                ["node", "--no-node-snapshot", str(Path(__file__).with_name("engine.cjs")),
                 str(bot), str(path / "world"), str(number), json.dumps(layout)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8", bufsize=1,
                start_new_session=True,
            )
            self._reader = Thread(target=self._read_frames, daemon=True)
            self._reader.start()
            self._state = self._next_frame()
            if self._state["source_sha256"] != instance["bot_sha256"] or self._state["ticks"] != 0:
                raise ValueError("wrong native Screeps bot or initial tick")
        except BaseException:
            self.close()
            raise

    def _read_frames(self):
        for line in self._child.stdout:
            if line.startswith(FRAME_PREFIX):
                self._frames.put(line[len(FRAME_PREFIX):])
        self._frames.put(None)

    def _next_frame(self):
        try:
            frame = self._frames.get(timeout=25)
        except Empty as exc:
            raise RuntimeError("native Screeps worker timed out") from exc
        if frame is None:
            raise RuntimeError("native Screeps worker exited before responding")
        return json.loads(frame)

    def spec(self):
        return {
            "adapter_version": ADAPTER_VERSION, "capabilities": dict(CAPABILITIES),
            "action_schema": {"type": "string", "enum": self._actions.copy()},
            "actions": "Send spawn, A and B orders in one string per tick.",
            "observation": "Native room summary after the last tick.",
        }

    def observe(self):
        result = {key: deepcopy(value) for key, value in self._state.items() if key != "source_sha256"}
        if self._room in ISSUE_TICK:
            result.setdefault("order", None)
        if "built" in result:
            result.setdefault("checkpoint", None)
        return result

    def step(self, action):
        if self._closed or action not in self._actions:
            raise ValueError("expected a valid order in an open Screeps run")
        before = self.success()
        self._child.stdin.write(action + "\n")
        self._child.stdin.flush()
        state = self._next_frame()
        if state["ticks"] != self._state["ticks"] + 1 or state["game_time"] != self._state["game_time"] + 1:
            raise RuntimeError("native Screeps clock did not advance by one")
        issued = self._goal["id"] and state["ticks"] >= self._goal["issued_at"]
        if state.get("order") != (self._goal if issued else None):
            raise RuntimeError("unexpected order disclosure")
        if "built" in state:
            expected = self._state.get("checkpoint")
            if state["ticks"] == CHECK_TICK:
                expected = {k: state[k] for k in ("ticks", "delivered", "upgraded", "built")}
            if state.get("checkpoint") != expected:
                raise RuntimeError("inconsistent native checkpoint")
        self._state = state
        return Transition(float(self.success() and not before),
                          terminated=state["ticks_to_level_2"] is not None)

    def success(self):
        return self._state["ticks_to_level_2"] is not None and self._fraction() == 1

    def _fraction(self):
        s = self._state
        return objective(self._room, s["controller_level"], s["controller_progress"],
                         s["delivered"], s["upgraded"], s.get("built", 0),
                         number=self._goal["id"], checkpoint=s.get("checkpoint"))

    def metrics(self):
        return {
            "success": int(self.success()), "controller_level": self._state["controller_level"],
            "controller_progress": self._state["controller_progress"],
            "ticks_to_level_2": self._state["ticks_to_level_2"], "native_ticks": self._state["ticks"],
            **({"built": self._state["built"]} if "built" in self._state else {}),
            "delivered": self._state["delivered"].copy(), "upgraded": self._state["upgraded"].copy(),
            "plan_sha256": self._digest, "round": self._round, "assignment": self._goal["id"],
            "order": deepcopy(self._state.get("order")), "checkpoint": deepcopy(self._state.get("checkpoint")),
            "objective_fraction": self._fraction(),
        }

    def fingerprint(self):
        return state_hash(self._state)

    def frame(self):
        # A live frame must never include the private assignment or pre-dispatch score.
        import numpy as np
        from PIL import Image, ImageDraw

        obs = self.observe()
        picture = Image.new("RGB", (640, 360), "#102335")
        pen = ImageDraw.Draw(picture)
        pen.text((20, 16), f"Screeps   {self._room}   tick {obs['ticks']}", fill="#76e0c1")
        rows = [
            f"Controller   level {obs['controller_level']}   {sum(obs['upgraded'])} / 200",
            f"Spawn energy   {obs['spawn_energy']}    Mines   {obs['source_energy']}",
            f"Deliveries A / B   {obs['delivered']}    Upgrades A / B   {obs['upgraded']}",
        ]
        for name, x, y, energy in obs["creeps"]:
            rows.append(f"Worker {name}   ({x}, {y})    energy {energy}")
        if "built" in obs:
            rows.append(f"Road   {obs['built']} / {obs['required']}")
        if "order" in obs:
            order = obs["order"]
            rows.append("Order pending" if order is None else
                        f"Order {order['id']}    deliver {order['deliveries']}    upgrade {order['upgrades']}")
        if obs.get("checkpoint"):
            snap = obs["checkpoint"]
            rows.append(f"Tick {snap['ticks']}   delivered {snap['delivered']}   "
                        f"upgraded {snap['upgraded']}   built {snap['built']}")
        for i, line in enumerate(rows):
            pen.text((20, 50 + i * 34), line, fill="#f4f7ff")
        return np.asarray(picture)

    def close(self):
        if self._closed:
            return
        self._closed = True
        if self._child is not None:
            try:
                self._child.stdin.write("close\n")
                self._child.stdin.flush()
                self._child.wait(timeout=3)
            except (BrokenPipeError, OSError, subprocess.TimeoutExpired):
                pass
            finally:
                # The native worker starts storage and engine subprocesses.
                with suppress(ProcessLookupError):
                    os.killpg(self._child.pid, signal.SIGKILL)
                self._child.wait()
                with suppress(BrokenPipeError):
                    self._child.stdin.close()
            if self._reader is not None:
                self._reader.join(timeout=3)
            self._child.stdout.close()
        self._temp.cleanup()
