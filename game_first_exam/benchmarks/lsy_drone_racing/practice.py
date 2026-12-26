"""Single sequential, restartable Level 0 service. No submitted code executes here."""
from concurrent.futures import ThreadPoolExecutor, wait
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
import os
from pathlib import Path
import secrets
import signal
import sys
import tomllib

# Nop trials can seal immediately. Load JAX only on the first reset.
BASE = tomllib.loads(Path(__file__).with_name("level0.toml").read_text())["env"]["track"]
DIMS = {"drone_mass": 1, "drone_inertia": 3, "drone_pos": 3, "drone_rpy": 3,
        "gate_pos": 3, "gate_rpy": 3, "obstacle_pos": 3}
SPEC = dict(protocol="lsy-drone-racing-program/1.0", freq=50, sensor_range=.7, max_steps=1500,
            level0=dict(track=BASE, offsets={}), offset_dimensions=DIMS,
            units="m, rad, kg, kg m^2", max_gates=32, max_obstacles=64, max_crossings=128)


def vector(v, size):
    return (isinstance(v, list) and len(v) == size and
            all(type(x) in (float, int) and math.isfinite(x) and abs(x) <= 100 for x in v))


def validate(course):
    if set(course) != {"track", "offsets"}:
        raise ValueError
    track = course["track"]
    if set(track) != set(BASE) or track["safety_limits"] != BASE["safety_limits"] or track["randomize"] is not False:
        raise ValueError
    for key, fields, maximum in [("gates", ["pos", "rpy"], 32), ("obstacles", ["pos"], 64),
                                  ("drones", ["pos", "rpy", "vel", "ang_vel"], 1)]:
        rows = track[key]
        if not isinstance(rows, list) or not 1 <= len(rows) <= maximum:
            raise ValueError
        for item in rows:
            if set(item) != set(fields) or not all(vector(item[k], 3) for k in fields):
                raise ValueError
    order = track["gate_order"]
    if not isinstance(order, list) or not 1 <= len(order) <= 128 or not all(
            type(i) is int and 1 <= abs(i) <= len(track["gates"]) for i in order):
        raise ValueError
    if not isinstance(course["offsets"], dict):
        raise ValueError
    settings = {}
    for key, bounds in course["offsets"].items():
        lo, hi = bounds
        if not vector(lo, DIMS[key]) or not vector(hi, DIMS[key]) or any(a > b for a, b in zip(lo, hi)):
            raise ValueError
        if key == "drone_mass":
            lo, hi = lo[0], hi[0]
        settings[key] = dict(fn="uniform", kwargs=dict(minval=lo, maxval=hi))
    return {"track": track, "randomizations": settings}


class Session:
    sealed = False
    game = None
    course = None
    runs = 0
    steps = 0

    def __init__(self, instance):
        self.instance = instance
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.pending = None

    def reset(self, course, seed):
        cfg = validate(course)
        if seed is None:
            seed = secrets.randbelow(2**31 - 1) + 1
        if type(seed) is not int or not 0 < seed < 2**31:
            raise ValueError
        if self.course == course:
            self.game.reset(seed)
        else:
            from adapter import Adapter
            game = Adapter(self.instance, seed=seed, course=cfg)
            if self.game is not None:
                self.game.close()
            self.game, self.course = game, copy.deepcopy(course)
        self.runs += 1
        return [self.game.observe(), {}]

    def step(self, action):
        if self.game is None:
            raise ValueError
        t = self.game.step(json.dumps(action))
        self.steps += 1
        return [self.game.observe(), t.reward, t.terminated, t.truncated, {}]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, code=200):
        raw = json.dumps(data, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def respond(self):
        # Cold compilation can outlast an idle HTTP connection. Keep one
        # operation in flight and let the client read its result without replay.
        path, future = session.pending
        if not wait([future], timeout=.25).done:
            self.reply(path, 202)
            return
        try:
            self.reply(future.result())
        except (TypeError, KeyError, ValueError, IndexError, OverflowError, RecursionError, AssertionError):
            self.reply("invalid practice configuration, command or episode state", 400)

    def do_GET(self):
        if self.path == "/spec":
            self.reply(SPEC)
        elif session.pending and self.path == session.pending[0]:
            self.respond()
        else:
            self.send_error(404)

    def do_POST(self):
        if session.sealed:
            self.send_error(410)
            return
        if session.pending and not session.pending[1].done():
            self.send_error(409)
            return
        self.connection.settimeout(15)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 65536:
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if self.path == "/reset":
                future = session.executor.submit(session.reset, data["course"], data["seed"])
            elif self.path == "/step":
                future = session.executor.submit(session.step, data["action"])
            else:
                raise ValueError
        except (TypeError, KeyError, ValueError, RecursionError):
            self.reply("invalid practice request", 400)
            return
        session.pending = ("/result/" + secrets.token_hex(12), future)
        self.respond()


def seal(*_):
    destination = Path("/data")
    record = dict(instance_sha256=hashlib.sha256(Path("/srv/instance.json").read_bytes()).hexdigest(),
                  practice_runs=session.runs, practice_steps=session.steps)
    (destination / "final.json").write_text(json.dumps(record))
    (destination / "collection.ready").touch()
    session.sealed = True


if __name__ == "__main__":
    session = Session(json.loads(Path("/srv/instance.json").read_bytes()))
    signal.signal(signal.SIGUSR1, seal)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    Path("/data/server.pid").write_text(str(os.getpid()))
    HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
