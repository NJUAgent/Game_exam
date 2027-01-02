"""Bounded-memory live evidence recording; rendering never decides the grade."""
from collections import deque
from io import BytesIO
import json
from pathlib import Path
from threading import Condition, Thread

import imageio.v2 as imageio
import numpy as np
from PIL import Image


class Recorder:
    def __init__(self, output, fps=6):
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=True)
        self.fps = fps
        self._pending = deque()
        self._queued_bytes = 0
        self._ready = Condition()
        self._worker = None
        self._closed = False
        self.submitted = self.written = self.dropped = 0
        self.error = None

    def event(self, record):
        with (self.output / "episode.jsonl").open("a") as stream:
            stream.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")

    def capture(self, render):
        if self.error or self._closed:
            return
        try:
            self.frame(render())
        except Exception as exc:  # A broken viewer must not turn a valid step into an environment fault.
            self.error = f"{type(exc).__name__}: {exc}"

    def frame(self, frame):
        if frame is None or self.error or self._closed:
            return
        try:
            if isinstance(frame, bytes):
                # Browser screenshots are immutable. Decode them on the encoder thread.
                pixels, size = frame, len(frame)
            else:
                if getattr(frame, "ndim", None) != 3 or frame.shape[-1] != 3 or str(frame.dtype) != "uint8":
                    raise TypeError("frame must be an HxWx3 uint8 RGB array or encoded bytes")
                # Renderers often reuse the same pixel buffer on the next step.
                pixels, size = frame.copy(order="C"), frame.nbytes
            if self._worker is None:
                worker = Thread(target=self._encode, name="replay-encoder", daemon=True)
                worker.start()
                self._worker = worker
            with self._ready:
                self.submitted += 1
                # Reserve the first and newest frames even at unusually large resolutions.
                while len(self._pending) >= 2 and (
                    len(self._pending) >= 64 or self._queued_bytes + size > 24 << 20
                ):
                    self._queued_bytes -= self._pending[1][1]
                    del self._pending[1]
                    self.dropped += 1
                self._pending.append((pixels, size))
                self._queued_bytes += size
                self._ready.notify()
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"

    def _encode(self):
        try:
            with imageio.get_writer(self.output / "replay.mp4", fps=self.fps, codec="libx264",
                                    macro_block_size=1, output_params=[
                                        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                                        "-threads", "1", "-preset", "veryfast", "-movflags", "+faststart",
                                    ]) as writer:
                while True:
                    with self._ready:
                        self._ready.wait_for(lambda: self._pending or self._closed)
                        if not self._pending:
                            break
                        pixels, size = self._pending.popleft()
                        self._queued_bytes -= size
                    if isinstance(pixels, bytes):
                        with Image.open(BytesIO(pixels)) as image:
                            pixels = np.asarray(image.convert("RGB"))
                    writer.append_data(pixels)
                    self.written += 1
            if self.written:
                Image.fromarray(pixels).save(self.output / "replay.last.png")
                if not (self.output / "replay.mp4").stat().st_size:
                    raise OSError("empty replay")
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"

    def close(self):
        with self._ready:
            if self._closed:
                return
            self._closed = True
            self._ready.notify()
        if self._worker is not None:
            self._worker.join(timeout=4)
            if self._worker.is_alive():
                self.error = "TimeoutError: replay encoder still busy"
        try:
            (self.output / "recording.json").write_text(json.dumps({
                "video_source": "live", "render_error": self.error, "fps": self.fps,
                "frames_submitted": self.submitted, "frames_written": self.written,
                "frames_dropped": self.dropped,
            }, indent=2) + "\n")
        except OSError:
            pass  # Optional recording diagnostics cannot invalidate the sealed game.
