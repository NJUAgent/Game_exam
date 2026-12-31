"""Serve Opus Magnum with room for a full Base64 submission and its request metadata."""
import json
import os
from pathlib import Path
import signal

from adapter import Adapter
from server import EnvironmentFault, Game, Handler as BaseHandler, HTTPServer, InvalidAction


class Handler(BaseHandler):
    """Only this simulator accepts requests larger than the standard 4096-byte envelope."""

    def do_POST(self):
        if self.path != "/submit":
            return self.reply(404, {"error": "unknown endpoint"})
        game = self.server.game
        # A 3,072-byte solution uses all 4,096 ASCII characters. Reserve room for
        # the step, field names and up to 80 JSON-escaped request ID characters.
        limit = 4096 + 1024
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= limit:
                raise ValueError(f"body must be 1..{limit} bytes")
            self.reply(200, game.submit(json.loads(self.rfile.read(length))))
        except InvalidAction as exc:
            self.reply(400, {"error_category": "invalid_action", "error": str(exc)})
        except (ValueError, TypeError) as exc:
            self.reply(400, {"error_category": "invalid_request", "error": str(exc)})
        except EnvironmentFault:
            self.reply(500, {"error_category": "environment", "error": "environment unavailable"})


class PuzzleGame(Game):
    def record_frame(self):
        # Keep rendering errors out of the native verdict.
        try:
            super().record_frame()
        except Exception as exc:
            self.recorder.error = f"{type(exc).__name__}: {exc}"


def main():
    assets = Path(__file__).parent
    instance = json.loads((assets / "instance.json").read_text())
    game = PuzzleGame.open(Adapter, instance, assets, "/data", float(os.environ["RCB_WALL_CLOCK_S"]))
    finish = collect = False

    def stop(signum, _frame):
        nonlocal finish, collect
        if signum == signal.SIGUSR1:
            collect = True
        else:
            finish = True

    with HTTPServer(("0.0.0.0", 8000), Handler) as server:
        server.game, server.timeout = game, 0.25
        signal.signal(signal.SIGUSR1, stop)
        signal.signal(signal.SIGTERM, stop)
        (game.output / "server.pid").write_text(str(os.getpid()))
        try:
            while not finish:
                if collect:
                    game.finalize("agent_finished")
                    (game.output / "collection.ready").touch()
                    collect = False
                server.handle_request()
                game.check_time()
        finally:
            game.close()


if __name__ == "__main__":
    main()
