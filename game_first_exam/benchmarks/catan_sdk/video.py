"""Offline browser for the Catan SDK replay."""
from contextlib import closing
import json
import mimetypes
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def browser_frames(root, render, size):
    from playwright.sync_api import sync_playwright

    def serve(route):
        uri = urlsplit(route.request.url)
        if uri.netloc != "replay.invalid" or uri.scheme != "http":
            return route.abort()
        if uri.path == "/":
            return route.fulfill(content_type="text/html", body='<body style="margin:0"><div id="game"></div>')
        path = (root / ("index.html" if uri.path == "/viewer" else uri.path.lstrip("/"))).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            return route.abort()
        mime = {".js": "application/javascript", ".fnt": "text/xml"}.get(path.suffix)
        route.fulfill(path=path, content_type=mime or mimetypes.guess_type(str(path))[0])

    if not (root / "ready").is_file():
        raise RuntimeError("offline viewer dependencies unavailable")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader", "--disable-dev-shm-usage"])
        try:
            page = browser.new_page(viewport=dict(zip(("width", "height"), size)), service_workers="block")
            page.set_default_timeout(8000)
            page.route("**/*", serve)
            page.goto("http://replay.invalid/")
            yield from render(page)
        finally:
            browser.close()


def encode(frames, target, fps):
    import imageio_ffmpeg
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-nostdin", "-y", "-threads", "1",
           "-f", "image2pipe", "-framerate", str(fps), "-vcodec", "mjpeg", "-i", "-",
           "-an", "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-movflags", "+faststart", str(target)]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    count = 0
    try:
        with process.stdin:
            for pixels in frames:
                process.stdin.write(pixels)
                count += 1
        if process.wait(timeout=12) or not count or not target.stat().st_size:
            raise RuntimeError("no playable native recording")
        return count
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def main(output):
    import replay
    if not (output / "reward.json").is_file():
        raise RuntimeError("grading must finish before rendering")
    info = {"video_source": "verifier_replay", "fps": replay.FPS, "render_error": None}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            temporary = Path(tmp) / "replay.mp4"
            with closing(replay.frames(Path("/opt/replay"), info)) as frames:
                info["frames_written"] = encode(frames, temporary, replay.FPS)
            shutil.move(temporary, output / "replay.mp4")
    except Exception as exc:
        info.update(video_source="fallback", render_error=f"{type(exc).__name__}: {exc}")
        print(info["render_error"], file=sys.stderr)
    (output / "recording.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main(Path("/logs/verifier"))
