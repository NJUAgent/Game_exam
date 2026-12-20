"""Local simulator entry point for tasks with live video or post-agent settlement."""
import json
import os
from pathlib import Path
import signal

from adapter import Adapter
from capture import Recorder
from server import Game, Handler, HTTPServer


# Only settling tasks ship this module in their pinned simulator.
if Path(__file__).with_name("settlement.py").is_file():
    from settlement import SettlingGame as Session
else:
    Session = Game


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
