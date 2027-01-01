"""Display the game client's paused terminal map. No gameplay is inferred from a save."""
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

FPS = 15


def _complete_png(path):
    # SDL writes world.png in place. Never decode a growing file or reopen it
    # after validation. IEND has fixed length and CRC in every complete PNG.
    data = path.read_bytes()
    if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
        return None
    from PIL import Image

    with Image.open(BytesIO(data)) as image:
        image.verify()
    with Image.open(BytesIO(data)) as image:
        if image.size != (3072, 1728):
            raise ValueError("unexpected OpenTTD viewport")
        return data, image.convert("RGB")


def terminal_map(binary, save, output):
    if not save.is_file() or not save.stat().st_size:
        raise ValueError("no final save")
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        (home / "scripts").mkdir()
        # Both railway scenarios use 256 by 256 maps.
        (home / "scripts/game_start.scr").write_text(
            "pause\nscrollto 128 128\nzoomto 3\nscreenshot normal size 3072 1728 world\n"
        )
        for kind, name in (("game", "LLMEval"), ("ai", "LLMCompany")):
            source = binary.parent.parent / kind / name
            if source.is_dir():
                shutil.copytree(source, home / kind / name)
        env = dict(os.environ, HOME=tmp, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        client = subprocess.Popen([
            binary, "-c", home / "openttd.cfg", "-x", "-s", "null", "-m", "null", "-v", "sdl",
            "-b", "32bpp-optimized", "-r", "1024x640", "-g", save.resolve(),
        ], cwd=home, env=env, stdout=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 20
            while client.poll() is None and time.monotonic() < deadline:
                for path in home.rglob("world.png"):
                    try:
                        snapshot = _complete_png(path)
                    except (OSError, SyntaxError):
                        continue
                    if snapshot is not None:
                        data, image = snapshot
                        output.write_bytes(data)
                        return image
                time.sleep(0.2)
            raise RuntimeError("OpenTTD did not export the terminal map")
        finally:
            if client.poll() is None:
                client.kill()
            client.wait()


def frames(output):
    world = terminal_map(Path("/opt/openttd/install/openttd"), Path("/evidence/terminal.sav"),
                         output / "terminal.png")
    yield from tour(world)


def tour(world):
    from PIL import Image, ImageDraw

    # Only the camera moves. Label the view so it cannot be confused with a time series.
    width, height = world.size
    for i in range(8 * FPS):
        t = i / (8 * FPS - 1)
        zoom = 1 + 1.2 * (t * t * (3 - 2 * t))
        x, y = width * (1 - 1 / zoom) / 2, height * (1 - 1 / zoom) / 2
        frame = world.resize((1024, 576), Image.Resampling.BILINEAR, box=(x, y, width - x, height - y))
        label = ImageDraw.Draw(frame)
        label.rectangle((8, 8, 212, 32), fill="#171c22")
        label.text((15, 14), "OpenTTD  |  Final map  |  Paused", fill="white")
        yield frame
