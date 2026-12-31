"""Render a trusted episode offline, after grade.py has sealed the verdict."""
import base64
from contextlib import closing
import hashlib
import json
import mimetypes
from pathlib import Path
import subprocess
import tempfile
import shutil
import sys
from urllib.parse import urlsplit


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def trajectory(data, instance):
    final = json.loads((data / "final.json").read_text())
    rows = [json.loads(line) for line in (data / "episode.jsonl").read_text().splitlines()]
    steps = [r for r in rows if r["event"] == "step"]
    if (not final["result_valid"] or final["instance_sha256"] != digest(instance)
            or rows[-1] != {"event": "final", **final}
            or [r["step"] for r in steps] != list(range(1, final["steps"] + 1))):
        raise ValueError("incomplete or mismatched trajectory")
    return final, steps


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


def canvas(page, index, progress):
    encoded = page.evaluate("([i,p]) => window.draw(i,p)", [index, progress])
    return base64.b64decode(encoded.split(",", 1)[1], validate=True)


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
