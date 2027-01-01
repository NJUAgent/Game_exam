"""The offline controller schedule starts on collection. The installed live player starts on /live."""
from contextlib import contextmanager
import hashlib
import json
from threading import Condition, Thread
import time
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import signal

from collect import freeze


class Receiver(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, code, value):
        data = json.dumps(value, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def do_GET(self):
        if self.path == "/spec":
            return self.reply(200, self.server.game.spec())
        self.send_error(404)

    def do_POST(self):
        # Public requests must never be able to run, inspect, or terminate a hidden match.
        self.send_error(405)

    def do_PUT(self):
        self.send_error(405)


class LiveReceiver(Receiver):
    """Only the staged live variant exposes these two player operations."""

    def do_GET(self):
        if self.path != "/live":
            return super().do_GET()
        live = self.server.live
        with live.changed:
            live.started = True
            value = {"done": live.done}
            if live.pending is not None:
                value.update(live.pending, reply_timeout_s=max(0, live.until - time.monotonic()),
                             time_left_s=max(0, live.deadline - time.monotonic()))
        self.reply(200, value)

    def do_POST(self):
        from evaluate import REPLY_LIMIT
        if self.path != "/act":
            return self.send_error(405)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= REPLY_LIMIT:
                return self.send_error(413)
            packet = json.loads(self.rfile.read(size))
            if (not isinstance(packet, dict) or packet.keys() != {"turn", "commands"}
                    or type(packet["turn"]) is not int):
                raise ValueError
        except (ValueError, RecursionError):
            return self.send_error(400)
        live = self.server.live
        with live.changed:
            valid = (live.pending is not None and packet["turn"] == live.turn
                     and time.monotonic() < live.until)
            # A lost receipt may be requested again, even after the match changes.
            # Never apply the retry to the new pending decision.
            if valid:
                live.last_packet = packet
                live.commands = packet["commands"]
                live.pending = None
                live.changed.notify_all()
            elif packet == live.last_packet:
                valid = True
        self.reply(200, {"accepted": valid})


# The native spatial_map is a base64 RL tensor. Do not place it, transport
# metadata, hidden schedule data or auxiliary rewards in the text context.
PLAYER_FIELDS = ("tick", "map_info", "economy", "military", "units", "buildings",
                 "production", "available_production", "visible_enemies", "visible_enemy_buildings")


class Callbacks:
    def __init__(self, stopped, seconds):
        self.stopped = stopped
        self.deadline = time.monotonic() + seconds
        self.changed = Condition()
        self.match = self.turn = 0
        self.started = self.done = False
        self.pending = self.last_packet = None

    @contextmanager
    def connect(self):
        self.match += 1
        yield self.act

    def act(self, name, obs):
        from evaluate import CALLBACK_SECONDS
        if name != "act":
            raise ValueError("Unexpected callback")
        with self.changed:
            self.turn += 1
            self.until = min(time.monotonic() + CALLBACK_SECONDS, self.deadline)
            self.pending = dict(turn=self.turn, match=self.match, observation={k: obs[k] for k in PLAYER_FIELDS})
            while self.pending is not None:
                left = self.until - time.monotonic()
                if left <= 0 or self.stopped():
                    self.pending = None
                    raise TimeoutError
                self.changed.wait(min(left, 0.2))
            return self.commands


def schedule(game, instance):
    for step in range(instance["max_steps"]):
        game.submit({"action": "evaluate", "expected_step": step, "request_id": f"match-{step}"})


def run_live(service, game, instance, stopped):
    import evaluate
    # No submitted program is executed. The receipt binds the trusted bridge,
    # while the model and installed controller are recorded by Harbor.
    game.adapter.receipt = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    evaluate.programs.add(game.adapter.receipt)
    live = service.live = Callbacks(stopped, int(os.environ["RCB_WALL_CLOCK_S"]))
    game.adapter.use_live(live.connect)
    worker = Thread(target=service.serve_forever, daemon=True)
    worker.start()
    try:
        # Health probes cannot start a match. Native watchdogs run in the main thread.
        while not live.started and not stopped() and time.monotonic() < live.deadline:
            time.sleep(0.1)
        schedule(game, instance)
        with live.changed:
            live.done = True
        while not stopped():
            time.sleep(0.1)
    finally:
        service.shutdown()
        worker.join()


def main():
    from adapter import ExamAdapter
    from server import Game

    output = Path("/data")
    instance = json.loads(Path("/srv/instance.json").read_text())
    # Agent time is enforced by Harbor. Hidden matches run within the original collection timeout.
    game = Game.open(ExamAdapter, instance, Path("/evidence"), output, wall_clock=43200)
    if game.final is not None:
        raise RuntimeError("Cannot initialize the frozen exam")
    collect = False

    def seal(*_):
        nonlocal collect
        collect = True

    try:
        live = os.environ.get("GAME_DIRECT_VIEW") == "direct_llm"
        with HTTPServer(("0.0.0.0", 8000), LiveReceiver if live else Receiver) as service:
            service.game = game
            service.timeout = 0.05
            signal.signal(signal.SIGUSR1, seal)
            (output / "server.pid").write_text(str(os.getpid()))
            if live:
                run_live(service, game, instance, lambda: collect)
            else:
                while not collect:
                    service.handle_request()
        if not live:
            game.adapter.receipt = freeze()
            schedule(game, instance)
        if not game.final or not game.final["result_valid"]:
            raise RuntimeError("Incomplete controller exam")
    except Exception as exc:
        if game.final is None:
            game.fault(exc, "collection")
        raise
    finally:
        game.close()
    (output / "collection.ready").touch()
    # Keep the container alive for Harbor's artifact collection.
    while True:
        signal.pause()


if __name__ == "__main__":
    main()
