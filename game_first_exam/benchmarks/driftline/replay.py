"""Offline gallery and MP4. Read immutable evidence, never execute a submission."""

import argparse
import gzip
import json
import math
from pathlib import Path

import imageio_ffmpeg as ffmpeg
from metric_rules import verify
from PIL import Image, ImageDraw, ImageFont
from progress import xyz
from vision import axes, prepare, view

ROOT = Path(__file__).parent
COLORS = [
    "#60f5c8",
    "#ff9168",
    "#bba4ff",
    "#fbe270",
    "#77caff",
    "#ff89bf",
    "#cdff87",
    "#f5f8ff",
]


def read(directory, name, color):
    final = json.loads((directory / "final.json").read_text())
    if not final["submission_sha256"] or not final["result_valid"]:
        raise ValueError("missing submission or invalid result")
    verify(directory, final)
    raw = (directory / "race.jsonl.gz").read_bytes()
    frames = []
    for n, line in enumerate(gzip.decompress(raw).splitlines()):
        tick, a, row, best = json.loads(line)
        state = row["state"]
        if tick != n:
            raise ValueError("trace discontinuity")
        if tick <= final["steps"]:
            q = state["orientation"]
            frames.append(
                [
                    tick,
                    *xyz(state["position"]),
                    *[q[k] for k in "xyzw"],
                    bool(row["respawn"]),
                    row["passed"],
                    best,
                    round(math.hypot(*xyz(state["velocity"])) * 3.6),
                    *(a or [0, 0, 0, False, False]),
                    state["steerAngle"],
                    *xyz(state["velocity"]),
                ]
            )
    if frames[-1][0] != final["steps"]:
        raise ValueError("missing terminal frame")
    return {
        "name": name,
        "color": color,
        "frames": frames,
        "m": final["metrics"],
        "key": final["instance_sha256"],
        "road_hash": final["road_sha256"],
        "track": final["env_id"],
        "trace": final["trajectory_sha256"],
    }


def map_view(road):
    image = Image.new("RGB", (1280, 720), "#0b1421")
    draw = ImageDraw.Draw(image)
    for i in range(0, 840, 40):
        draw.line((i, 92, i, 719), fill="#142234")
    for j in range(92, 720, 40):
        draw.line((0, j, 839, j), fill="#142234")
    pts = road["points"]
    xs, _, zs = zip(*(p["c"] for p in pts))
    scale = min(754 / (max(xs) - min(xs)), 527 / (max(zs) - min(zs)))

    def project(x, y, z):
        return (
            round(414 - (x - (max(xs) + min(xs)) / 2) * scale),
            round(399 - (z - (max(zs) + min(zs)) / 2) * scale - y * 0.48),
        )

    route = [project(*p["c"]) for p in pts]
    for width, color in [(25, "#070e17"), (19, "#6b829c"), (15, "#2c3d52")]:
        draw.line(route + route[:1], fill=color, width=width, joint="curve")
    for i, g in enumerate(road["gates"], 1):
        p = min(pts, key=lambda p: abs(p["s"] - g["s"]))
        x, y = project(*p["c"])
        draw.ellipse((x - 10, y - 10, x + 10, y + 10), fill="#d6e0eb")
        draw.text(
            (x, y), str(i), font=ImageFont.load_default(14), anchor="mm", fill="#182434"
        )
    draw.rounded_rectangle((841, 94, 1261, 700), 18, fill="#142335")
    return image, project


def video(out, cars, road):
    base, project = map_view(road)
    tiles = prepare(road)
    font = {n: ImageFont.load_default(n) for n in (14, 16, 18, 20, 22, 26, 30, 36)}
    fps = 30
    ticks = max(c["m"]["race_ticks"] for c in cars)
    frames = math.ceil(ticks * fps / 100) + 1
    writer = ffmpeg.write_frames(
        str(out / "replay.mp4"),
        base.size,
        fps=fps,
        codec="libx264",
        quality=7,
        output_params=[
            "-preset",
            "ultrafast",
            "-threads",
            "2",
            "-movflags",
            "+faststart",
        ],
        macro_block_size=1,
    )
    writer.send(None)
    indices = [0] * len(cars)
    try:
        for i in range(frames):
            t = min(ticks, round(i * 100 / fps))
            im = base.copy()
            d = ImageDraw.Draw(im)

            def label(x, y, s, n=18, c="#dce8fa", draw=d):
                draw.text((x, y), s, font=font[n], fill=c)

            label(28, 22, "DRIFTLINE", 36, "#60f5c8")
            label(
                260,
                33,
                cars[0]["track"].split("-")[-1].upper() + "    /    TIME TRIAL",
                20,
            )
            label(874, 23, f"{t / 100:06.2f} s", 36)
            label(1094, 35, "GHOSTS" if len(cars) > 1 else "REPLAY", 18, "#90abc7")
            for j, c in enumerate(cars):
                f = c["frames"]
                while indices[j] + 1 < len(f) and f[indices[j] + 1][0] <= t:
                    indices[j] += 1
                a = f[indices[j]]
                state = {
                    "position": dict(zip("xyz", a[1:4])),
                    "orientation": dict(zip("xyzw", a[4:8])),
                }
                color = c["color"]
                if j == 0:
                    if i % 3 == 0 or i == frames - 1:
                        chase = view(tiles, state).resize(
                            (384, 218), Image.Resampling.BILINEAR
                        )
                    im.paste(chase, (858, 112))
                    label(
                        864,
                        340,
                        f"{a[11]:3d} km/h     CP {a[9]} / {len(road['gates'])}",
                        20,
                    )
                    label(
                        864,
                        373,
                        f"THR {int(a[12] * 100):3d}     BRK {int(a[13] * 100):3d}     STR {int(a[14] * 100):+d}",
                        16,
                        "#8ba8c6",
                    )
                x, y = project(*a[1:4])
                line = f[max(0, indices[j] - 60) : indices[j] + 1]
                trail = []
                for b in line:
                    if b[8]:
                        trail = []
                    trail.append(project(*b[1:4]))
                if len(trail) > 1:
                    d.line(trail, fill=color, width=4)
                dx, _, dz = axes(state["orientation"])[2]
                d.ellipse(
                    (x - 10, y - 10, x + 10, y + 10),
                    fill=color,
                    outline="#091421",
                    width=2,
                )
                d.line((x, y, x - 11 * dx, y - 11 * dz), fill="#081b25", width=3)
                m = c["m"]
                status = f"{100 * a[10] / m['length_mm']:.1f}%"
                if t >= m["race_ticks"]:
                    status = f"{a[0] / 100:.2f} s" if m["finished"] else "DNF " + status
                label(865, 422 + 32 * j, c["name"][:20], 18, color)
                label(1126, 422 + 32 * j, status, 18, color)
            writer.send(im.tobytes())
            if i == frames // 3:
                im.save(out / "poster.jpg", quality=90)
        im.save(out / "replay.last.png")
    finally:
        writer.close()
    return frames


def export(dirs, out, names, road=None):
    if not 1 <= len(dirs) <= 8 or len(names) != len(dirs):
        raise ValueError("supply 1 to 8 named trials")
    cars = [read(Path(d), n, color) for d, n, color in zip(dirs, names, COLORS)]
    if len({(c["key"], c["road_hash"]) for c in cars}) != 1:
        raise ValueError("incompatible trials")
    if road is None:
        road = json.loads((Path(dirs[0]) / "road.json").read_text())
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "road.json").write_text(json.dumps(road, separators=(",", ":")))
    data = json.dumps(
        {"cars": cars, "road": road}, separators=(",", ":"), allow_nan=False
    ).replace("<", r"\u003c")
    (out / "index.html").write_text(
        (ROOT / "player.html")
        .read_text()
        .replace("/*PAYLOAD*/", data)
        .replace(
            "/*SCENE*/",
            (ROOT / "scene.js").read_text().replace("</script", r"<\/script"),
            1,
        )
    )
    frames = video(out, cars, road)
    (out / "recording.json").write_text(
        json.dumps(
            {
                "video_source": "live",
                "render_error": None,
                "frames": frames,
                "fps": 30,
                "inputs": [c["trace"] for c in cars],
                "labels": names,
                "compatibility": cars[0]["key"],
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dirs", nargs="+", type=Path)
    parser.add_argument("--names", nargs="+")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    export(args.dirs, args.out, args.names or [p.name for p in args.dirs])
