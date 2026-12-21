"""Receive a snapshot. Start the hidden schedule only on Harbor's private collection signal."""
import fcntl
import hashlib
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import signal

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
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self.send_error(400)
            return
        if (self.path not in ("/submission", "/missing") or self.headers.get("Transfer-Encoding")
                or not 0 <= size <= 2**31 or (self.path == "/missing" and size)):
            self.send_error(400)
            return
        target = self.server.directory / "solution.py"
        pending = target.with_suffix(".part")
        digest = hashlib.sha256()
        if self.path == "/missing":
            target.unlink(missing_ok=True)
            receipt = "missing"
        else:
            try:
                with pending.open("wb") as f:
                    while size:
                        data = self.rfile.read(min(size, 65536))
                        if not data:
                            self.send_error(400)
                            return
                        f.write(data)
                        digest.update(data)
                        size -= len(data)
                pending.chmod(0o444)
                pending.replace(target)
            finally:
                pending.unlink(missing_ok=True)
            receipt = digest.hexdigest()
        self.server.receipt = receipt
        self.reply(200, {"sha256": receipt})


def main():
    from adapter import ExamAdapter
    from offline import restrict_network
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
            service.directory = Path("/submission")
            service.receipt = None
            service.timeout = 0.05
            signal.signal(signal.SIGUSR1, seal)
            # One blocking collection wait costs no repeated shell or sleep processes.
            latch = (output / "server.pid").open("w")
            fcntl.flock(latch, fcntl.LOCK_EX)
            latch.write(str(os.getpid()))
            latch.flush()
            while not collect:
                service.handle_request()
            if service.receipt is None:
                raise RuntimeError("No collection receipt")
            game.adapter.receipt = service.receipt
        restrict_network(simulator=True)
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
    latch.close()
    # Keep the container alive for Harbor's artifact collection.
    while True:
        signal.pause()


if __name__ == "__main__":
    main()
