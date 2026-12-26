"""Post-race top view from the controller's observations, never privileged simulator state."""
import hashlib
import json

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 10
STRIDE = 50 // FPS


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def render_video(out, rows):
    trace = out / "episode.jsonl"
    video = out / "replay.mp4"
    meta = dict(video_source="controller_observations", fps=FPS, stride=STRIDE,
                episode_sha256=digest(trace), races=[], render_error=None)
    try:
        title = ImageFont.load_default(size=20)
        small = ImageFont.load_default(size=15)
        with imageio.get_writer(video, fps=FPS, codec="libx264",
                                output_params=["-threads", "1", "-preset", "veryfast"]) as writer:
            with trace.open() as events:
                for line in events:
                    event = json.loads(line)
                    race, tick = event["race"], event["step"]
                    row = rows[race - 1]
                    if tick == 0:
                        path = []
                        meta["races"].append(dict(race=race, steps=[], status=row["status"]))
                    obs = event.get("obs")
                    if obs:
                        path.append(xy(obs["pos"]))
                    last = tick == row["steps"]
                    if tick % STRIDE and not last:
                        continue
                    frame = Image.new("RGB", (640, 448), "#101e30")
                    pen = ImageDraw.Draw(frame)
                    pen.text((20, 16), f"LSY   /   Level 2     {race:02d} of {len(rows)}", "#eef5ff", title)
                    pen.text((440, 16), f"Step {tick:04d}    {max(0, tick-1)/50:.2f} s", "#99dffe", title)
                    if obs:
                        course(pen, obs, path, small)
                        pen.text((20, 398), f"Gates  {obs['n_gates_passed']}/5       Height  {obs['pos'][2]:.2f} m",
                                 "#e4eef7", title)
                    if last:
                        pen.text((610, 398), row["status"].upper(), "#ffd07d", title, anchor="ra")
                    for _ in range(FPS if last else 1):
                        writer.append_data(np.asarray(frame))
                        meta["races"][-1]["steps"].append(tick)
        meta["video_sha256"] = digest(video)
    except Exception as exc:  # Video is for review only. Preserve the independent verdict.
        meta["render_error"] = f"{type(exc).__name__}: {exc}"
    (out / "recording.json").write_text(json.dumps(meta) + "\n")


def xy(position):
    return (round(320 + 108 * position[0]), round(218 - 108 * position[1]))


def course(pen, obs, path, font):
    pen.rectangle((50, 56, 590, 380), fill="#1a3045", outline="#587285")
    for x in range(104, 590, 54):
        pen.line((x, 56, x, 380), "#243f55")
    for y in range(110, 380, 54):
        pen.line((50, y, 590, y), "#243f55")
    for p, seen in zip(obs["obstacles_pos"], obs["obstacles_visited"]):
        x, y = xy(p)
        pen.ellipse((x-5, y-5, x+5, y+5), "#ff8b78" if seen else "#916963")
    for i, (p, q, seen) in enumerate(zip(obs["gates_pos"], obs["gates_quat"], obs["gates_visited"])):
        x, y = xy(p)
        a, b, c, d = q
        dx, dy = 22 * 2 * (a*b - c*d), -22 * (1 - 2 * (a*a + c*c))
        color = "#50ded7" if seen else "#8da4b5"
        pen.line((x-dx, y-dy, x+dx, y+dy), color, 5)
        pen.text((x+8, y-19), str(i+1), color, font)
    if len(path) > 1:
        pen.line(path, "#ffcc69", 3)
    x, y = path[-1]
    pen.ellipse((x-5, y-5, x+5, y+5), "#ffffff")
