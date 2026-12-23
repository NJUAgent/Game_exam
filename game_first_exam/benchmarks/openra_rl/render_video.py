"""Render native OpenRA replays after independent verification."""
import json
from pathlib import Path
import sys

import imageio_ffmpeg
from PIL import Image

import program


def native_video(path, frames, fps):
    writer = None
    count = 0
    try:
        for frame in frames:
            if not isinstance(frame, Image.Image) or frame.mode != "RGB":
                raise ValueError("expected an RGB image from the OpenRA viewer")
            width, height = frame.size
            if writer is None:
                size = (width, height)
                writer = imageio_ffmpeg.write_frames(
                    str(path), size, fps=fps, codec="libx264", macro_block_size=1,
                    output_params=["-threads", "1", "-preset", "veryfast", "-movflags", "+faststart"],
                )
                writer.send(None)
            if (width, height) != size:
                raise ValueError("native replay changed dimensions")
            writer.send(frame.tobytes())
            count += 1
    finally:
        if writer is not None:
            writer.close()
    if not count or not path.stat().st_size:
        raise ValueError("empty native replay")
    return count


def render_video(path):
    target = Path(path)
    temporary = target.with_suffix(".partial.mp4")
    try:
        frames = program.replay_frames(Path("/evidence"))
        try:
            count = native_video(temporary, frames, program.video_fps)
        finally:
            frames.close()
        temporary.replace(target)
        data = {"video_source": "verifier_replay", "fps": program.video_fps,
                "frames_written": count, "render_error": None}
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        data = {"video_source": "verifier_replay", "render_error": str(exc)}
        print(f"Replay unavailable: {exc}", file=sys.stderr)
    target.with_name("recording.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    render_video(sys.argv[1])
