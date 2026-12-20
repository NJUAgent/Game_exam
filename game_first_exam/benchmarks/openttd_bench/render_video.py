"""Show the paused OpenTTD final map, or a labelled summary after verification."""
from contextlib import closing
import json
from pathlib import Path
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

import replay


def summary_frames(scores):
    frame = Image.new("RGB", (1024, 576), "#102438")
    draw = ImageDraw.Draw(frame)
    font = ImageFont.load_default(size=26)
    draw.text((44, 40), "OpenTTD  |  Final accounts", font=font, fill="#60dec7")
    rows = [
        ("Final year", int(scores["final_year"])),
        ("Operating profit", f"{scores['operating_profit']:,.0f}"),
        ("Rail vehicles", int(scores["vehicles"])),
        ("Stations", int(scores["stations"])),
    ]
    if "value/rank:place" in scores:
        rows.append(("Profit rank", int(scores["value/rank:place"])))
    else:
        rows.append(("Passengers delivered", int(scores["value/ratio_to_target:cargo_delivered_pass"])))
    rows.append(("Score", f"{scores['exam_score']:.2f} / 100"))
    for i, (label, value) in enumerate(rows):
        draw.text((44, 116 + 60 * i), label, font=font)
        draw.text((520, 116 + 60 * i), str(value), font=font)
    for _ in range(4 * replay.FPS):
        yield frame


def render(output, summary=False):
    scores = json.loads((output / "reward.json").read_bytes())
    target = output / "replay.mp4"
    temporary = output / "replay.partial.mp4"
    info = {"video_source": "final_accounts" if summary else "terminal_map",
            "fps": replay.FPS, "frames_written": 0, "render_error": None}
    if summary:
        frames = summary_frames(scores)
    else:
        info.update(renderer="OpenTTD", paused=True)
        frames = replay.frames(output)
    try:
        writer = imageio_ffmpeg.write_frames(
            str(temporary), (1024, 576), fps=replay.FPS, codec="libx264",
            output_params=["-threads", "1", "-preset", "veryfast", "-movflags", "+faststart"],
        )
        with closing(frames), closing(writer):
            writer.send(None)
            for frame in frames:
                writer.send(frame.tobytes())
                info["frames_written"] += 1
        if not info["frames_written"] or not temporary.stat().st_size:
            raise ValueError("Empty OpenTTD recording")
        temporary.replace(target)
    except Exception as exc:
        info["render_error"] = str(exc)
        raise
    finally:
        temporary.unlink(missing_ok=True)
        (output / "recording.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    render(Path("/logs/verifier"), summary="--summary" in sys.argv[1:])
