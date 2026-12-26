"""Fast top-down review video from the same native frames as the archived replays."""
import gzip
import json
import subprocess


def render(out, records):
    from imageio_ffmpeg import get_ffmpeg_exe
    from PIL import Image, ImageDraw
    size = (480, 320)
    args = [get_ffmpeg_exe(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
            "-pix_fmt", "rgb24", "-s", "480x320", "-r", "12", "-i", "-",
            "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", str(out / "replay.mp4")]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        try:
            for record in records:
                with gzip.open(out / record["replay"], "rt") as f:
                    replay = json.load(f)
                track = replay["track"]
                xs, ys = track["x"], track["y"]
                x0, y0 = min(xs), min(ys)
                scale = min(438 / max(1, max(xs) - x0), 245 / max(1, max(ys) - y0))
                def point(x, y):
                    return (20 + (x - x0) * scale, 285 - (y - y0) * scale)
                points = list(map(point, xs, ys))
                base = Image.new("RGB", size, "#101924")
                draw = ImageDraw.Draw(base)
                draw.line(points + points[:1], fill="#9fb1be", width=3)
                draw.text((14, 10), track["name"] + "   |   " + record["status"], fill="white")
                frames = replay["cars"][0]["frames"]
                indices = sorted(set(range(0, len(frames["x"]), 30)) | {len(frames["x"]) - 1})
                for i in indices:
                    frame = base.copy()
                    draw = ImageDraw.Draw(frame)
                    x, y = point(frames["x"][i], frames["y"][i])
                    draw.ellipse((x-4, y-4, x+4, y+4), fill="#ffb843")
                    draw.text((14, 300), f'{max(0, i/50-3):.2f} s     {frames["speed"][i]*3.6:.0f} km/h', fill="white")
                    proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("could not encode native replay")
