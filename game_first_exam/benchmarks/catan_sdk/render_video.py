"""Display verified Catan results if the optional SDK viewer is unavailable."""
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
            title = f"{row['group']}    Seed {row['seed']}    Seat {row['seat']}    {row['order']}"
            keys = ("win", "vp", "place", "turns", "turn_limit", "invalid", "failure")
            yield title, {k: row[k] for k in keys if k in row}
    yield "Final results", scores


def render_video(path):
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
