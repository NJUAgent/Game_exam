"""ReconChess sidecar. Keep video compression off the player's action clock."""
from collections import deque
import json
import os
from pathlib import Path
import signal
from threading import Condition, Thread

import imageio.v2 as imageio
from PIL import Image

from adapter import Adapter
from recording import Recorder
from server import Game, Handler, HTTPServer


class BoardRecorder(Recorder):
    """Log events synchronously as usual. Encode bounded, owned RGB snapshots in order."""

    def __init__(self, output):
        super().__init__(output)
        self.frames = deque(maxlen=20)  # Under 24 MiB of 640 x 640 RGB.
        self.ready = Condition()
        self.closed = False
        self.encoder = None
        self.submitted = self.written = 0

    def frame(self, frame):
        if frame is None or self.error or self.closed:
            return
        self.submitted += 1
        try:
            if self.encoder is None:
                self.encoder = Thread(target=self._encode, daemon=True)
                self.encoder.start()
            pixels = frame.copy(order="C")
            with self.ready:
                if len(self.frames) == self.frames.maxlen:
                    del self.frames[1]  # Keep the first and latest boards under load.
                self.frames.append(pixels)
                self.ready.notify()
        except Exception as exc:
            self.error = str(exc)

    def _encode(self):
        try:
            with imageio.get_writer(self.output / "replay.mp4", fps=Adapter.video_fps,
                                    codec="libx264", macro_block_size=1,
                                    output_params=["-threads", "1", "-preset", "veryfast",
                                                   "-movflags", "+faststart"]) as writer:
                while True:
                    with self.ready:
                        self.ready.wait_for(lambda: self.frames or self.closed)
                        if not self.frames:
                            break
                        pixels = self.frames.popleft()
                    writer.append_data(pixels)
                    self.written += 1
            if self.written:
                Image.fromarray(pixels).save(self.output / "replay.last.png")
        except Exception as exc:
            self.error = str(exc)

    def close(self):
        with self.ready:
            if self.closed:
                return
            self.closed = True
            self.ready.notify()
        if self.encoder is not None and self.encoder.is_alive():
            self.encoder.join(timeout=4)
            if self.encoder.is_alive():
                self.error = "Replay encoder still busy"
        try:
            (self.output / "recording.json").write_text(json.dumps({
                "video_source": "live", "render_error": self.error, "fps": Adapter.video_fps,
                "frames_submitted": self.submitted, "frames_written": self.written,
                "frames_dropped": self.submitted - self.written,
            }, indent=2) + "\n")
        except OSError:
            pass  # Video diagnostics cannot affect the sealed verdict.


class ReconChessGame(Game):
    def _setup(self, instance, output, wall_clock):
        super()._setup(instance, output, wall_clock)
        # Game has written the start event but has not captured its first frame yet.
        self.recorder = BoardRecorder(output)

    def record_frame(self):
        if not self.recorder.error:
            try:
                super().record_frame()
            except Exception as exc:
                # An unavailable viewer must not turn a valid turn into a loss.
                self.recorder.error = f"{type(exc).__name__}: {exc}"


def main():
    assets = Path(__file__).parent
    instance = json.loads((assets / "instance.json").read_text())
    game = ReconChessGame.open(Adapter, instance, assets, "/data", float(os.environ["RCB_WALL_CLOCK_S"]))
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
