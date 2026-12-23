"""Local simulator entry point for tasks with live video or post-agent settlement."""
import json
import os
from pathlib import Path
import signal

from adapter import Adapter
from capture import Recorder
from server import EnvironmentFault, Game, Handler as BaseHandler, HTTPServer, InvalidAction


# Only settling tasks ship this module in their pinned simulator.
if Path(__file__).with_name("settlement.py").is_file():
    from settlement import SettlingGame as Session
else:
    Session = Game


class Handler(BaseHandler):
    """Allow a full text action plus its JSON envelope in the recorded service."""

    def do_POST(self):
        if self.path != "/submit":
            return self.reply(404, {"error": "unknown endpoint"})
        game = self.server.game
        # A 3,072-byte solution uses all 4,096 ASCII characters. Reserve room for
        # the step, field names and up to 80 JSON-escaped request ID characters.
        schema = game.spec().get("action_schema", {})
        limit = max(4096, schema.get("max_length", 0) + 1024)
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


class RecordedGame(Session):
    def _setup(self, instance, output, wall_clock):
        super()._setup(instance, output, wall_clock)
        self.recorder = Recorder(output)
        self._last_frame_step = None

    def record_frame(self, *, force=False):
        if self.adapter is None or self._last_frame_step == self.steps:
            return
        if force or self.steps % getattr(self.adapter, "video_stride", 1) == 0:
            self.recorder.fps = getattr(self.adapter, "video_fps", self.recorder.fps)
            self.recorder.capture(lambda: getattr(self.adapter, "encoded_frame", self.adapter.frame)())
            self._last_frame_step = self.steps

    def _seal(self, reason, success, metrics, error=None):
        if error is None:
            self.record_frame(force=True)
        super()._seal(reason, success, metrics, error)


def main():
    assets = Path(__file__).parent
    instance = json.loads((assets / "instance.json").read_text())
    game = RecordedGame.open(Adapter, instance, assets, "/data", float(os.environ["RCB_WALL_CLOCK_S"]))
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
