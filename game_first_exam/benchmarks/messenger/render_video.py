"""Render trusted game replays when available, otherwise show verified results."""
import json
from pathlib import Path
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont


def pages(scores):
    evidence = Path("/evidence/results.jsonl")
    if evidence.exists():
        for line in evidence.read_text().splitlines():
            row = json.loads(line)
            title = f"{row['group']}    Seed {row['seed']}"
            details = {k: v for k, v in row.items() if k not in ("program_sha256", "group", "seed")}
            if "rewards" in details:
                rewards = details.pop("rewards")
                details.update(moves=len(rewards), pickup=any(v > 0 for v in rewards), delivered=1 in rewards)
            yield title, details
    yield "Final results", scores


def native_video(path, frames, fps):
    writer = None
    count = 0
    try:
        for frame in frames:
            if isinstance(frame, Image.Image) and frame.mode == "RGB":
                width, height = frame.size
            elif frame.ndim == 3 and frame.shape[-1] == 3 and str(frame.dtype) == "uint8":
                height, width, _ = frame.shape
            else:
                raise ValueError("expected RGB pixels from native renderer")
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
    if Path(__file__).with_name("program.py").exists():
        import program as adapter
        if hasattr(adapter, "replay_frames"):
            target = Path(path)
            temporary = target.with_suffix(".partial.mp4")
            try:
                frames = adapter.replay_frames(Path("/evidence"))
                try:
                    count = native_video(temporary, frames, adapter.video_fps)
                finally:
                    frames.close()
                temporary.replace(target)
                data = {"video_source": "verifier_replay", "fps": adapter.video_fps,
                        "frames_written": count, "render_error": None}
            except Exception as exc:
                temporary.unlink(missing_ok=True)
                data = {"video_source": "verifier_replay", "render_error": str(exc)}
                print(f"Replay unavailable: {exc}", file=sys.stderr)
            target.with_name("recording.json").write_text(json.dumps(data, indent=2) + "\n")
            return
    rewards = json.loads(Path("/logs/verifier/reward.json").read_text())
    font = ImageFont.load_default(size=21)
    writer = imageio_ffmpeg.write_frames(path, (768, 432), fps=4, codec="libx264")
    writer.send(None)
    try:
        for title, values in pages(rewards):
            items = list(values.items())
            for offset in range(0, len(items), 10):
                frame = Image.new("RGB", (768, 432), "#102438")
                draw = ImageDraw.Draw(frame)
                draw.text((28, 24), title, font=font, fill="#60dec7")
                for i, (key, value) in enumerate(items[offset:offset+10]):
                    draw.text((28, 74 + i * 33), f"{key}   {value}"[:65], font=font)
                for _ in range(8 if title == "Final results" else 3):
                    writer.send(frame.tobytes())
    finally:
        writer.close()


if __name__ == "__main__":
    render_video(sys.argv[1])
