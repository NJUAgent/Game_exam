"""Keep company control native. Only the trusted collection hook can close the world."""
import json
import os
from pathlib import Path
import signal

from adapter import Adapter
from server import Game, Handler, HTTPServer

DATA = Path("/data")


class Status(Handler):
    # The public client can check readiness. All gameplay uses the authenticated
    # company API. Do not expose the internal settlement action or admin token.
    def do_GET(self):
        if self.path not in ("/spec", "/status"):
            return self.reply(404, {"error": "use the company API"})
        return super().do_GET()

    def do_POST(self):
        self.reply(405, {"error": "use the company API"})


def main():
    instance = json.loads(Path("/srv/instance.json").read_bytes())
    game = Game.open(Adapter, instance, None, DATA, float(os.environ["RCB_WALL_CLOCK_S"]))
    if game.final is not None:
        game.close()
        raise RuntimeError("Railway did not initialize; see episode.jsonl")
    collected = stopping = False

    def signal_handler(sig, _frame):
        nonlocal collected, stopping
        if sig == signal.SIGUSR1:
            collected = True
        else:
            stopping = True

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGUSR1, signal_handler)
    try:
        with HTTPServer(("0.0.0.0", 8001), Status) as server:
            server.game, server.timeout = game, 0.25
            (DATA / "server.pid").write_text(str(os.getpid()))
            while not stopping:
                if not game.adapter.alive():
                    raise RuntimeError("OpenTTD exited unexpectedly")
                if collected:
                    # The monitor sealed the limits and the company seat is stopped.
                    # Only simulation of the remaining years occurs past that deadline.
                    if game.final is None:
                        game.submit({"action": "settle", "expected_step": 0, "request_id": "collect"})
                    if not game.final or not game.final["result_valid"]:
                        raise RuntimeError("Missing native settlement")
                    (DATA / "collection.ready").touch()
                    collected = False
                server.handle_request()
    finally:
        game.close()


if __name__ == "__main__":
    main()
