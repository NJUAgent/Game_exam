"""Seal the submission and start the hidden schedule only on the private collection signal."""
import json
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
        with HTTPServer(("0.0.0.0", 8000), Receiver) as service:
            service.game = game
            service.timeout = 0.05
            signal.signal(signal.SIGUSR1, seal)
            (output / "server.pid").write_text(str(os.getpid()))
            while not collect:
                service.handle_request()
        game.adapter.receipt = freeze()
        # The trusted OpenRA engine requires local gRPC. Only the separate controller is offline.
        for step in range(instance["max_steps"]):
            game.submit({"action": "evaluate", "expected_step": step, "request_id": f"match-{step}"})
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
