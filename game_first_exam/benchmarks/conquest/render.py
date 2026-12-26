"""Render the actual full-map snapshots from the first duel as a region ledger."""
import gzip
import subprocess

from PIL import Image, ImageDraw
import imageio_ffmpeg


def render(out, game):
    lines = gzip.decompress((out / game["replay"]).read_bytes()).decode().splitlines()
    frames = [s.split()[1:] for s in lines if s.startswith("PLR1|-->|update_map ")]
    colors = {"PLR1": "#16699d", "PLR2": "#a63d29", "neutral": "#465363"}
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "rawvideo", "-pixel_format",
           "rgb24", "-video_size", "800x528", "-framerate", "4", "-i", "-", "-c:v", "libx264",
           "-threads", "1", "-pix_fmt", "yuv420p", str(out / "replay.mp4")]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for i, values in enumerate(frames):
            image = Image.new("RGB", (800, 528), "#101825")
            draw = ImageDraw.Draw(image)
            draw.text((20, 13), f"CONQUEST   /   {game['seed']}    |    Map update {i+1}", font_size=23)
            for j, seat in enumerate(colors):
                draw.text((20+j*250, 52), seat + "   " + (game["players"] + [""])[j],
                          fill=("skyblue", "salmon", "silver")[j], font_size=18)
            for k in range(0, len(values), 3):
                region, owner, armies = values[k:k+3]
                n = int(region)-1
                x, y = 18+n%7*110, 86+n//7*66
                draw.rounded_rectangle((x, y, x+102, y+58), 6, colors[owner])
                draw.text((x+5, y+4), "R"+region, font_size=14)
                draw.text((x+52, y+37), armies, anchor="mm", font_size=23)
            if i == len(frames)-1:
                draw.text((20, 488), "Result   " + game["winner"] + "   /   " + game["reason"], font_size=21)
            ff.stdin.write(image.tobytes() * (8 if i == len(frames)-1 else 1))
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("replay encoding failed")
