"""Export a complete offline native WebGL viewer, plus optional 3D-only video encoding."""

import argparse, gzip, json, hashlib, os, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CSS = """
#keys,#touch,#result{display:none!important}
#review{position:fixed;z-index:35;bottom:14px;left:2%;width:96%;padding:8px 14px;display:flex;gap:14px;align-items:center;background:#08162bea;border:1px solid #5581a8;border-radius:14px;color:#fff;font:600 14px system-ui}
#review button{font:inherit;color:white;background:#244869;border:0;border-radius:8px;padding:7px 14px;cursor:pointer}
#review button:hover{background:#2d6597}
#review #play{background:#ffd23a;color:#101933;min-width:64px}
#seek{flex:1;min-width:50px;accent-color:#ffd23a;cursor:pointer}
#stamp{font-variant-numeric:tabular-nums}
#verdict:not(:empty){position:fixed;top:25%;left:50%;transform:translateX(-50%);border-radius:12px;background:#08162bd9;color:#ffd23a;font:italic 900 32px system-ui;padding:12px 28px}
#speedo,#gaugebox{bottom:80px}#bigrank{bottom:148px}
@media(max-width:860px){#stage,#stamp{display:none}#review{gap:5px;padding:5px}#review button{padding:5px}}
"""


def export(folder):
    from adapter import upstream

    folder = Path(folder)
    f = json.loads((folder / "final.json").read_text())
    road = json.loads((folder / "road.json").read_text())
    trace = folder / "race.jsonl.gz"
    if hashlib.sha256(trace.read_bytes()).hexdigest() != f["trajectory_sha256"]:
        raise ValueError("trace hash")
    with gzip.open(trace, "rt") as data:
        frames = [json.loads(x)[2] for x in data]
    payload = dict(
        map=road["map"], fields=road["fields"], metrics=f["metrics"], frames=frames
    )
    raw = json.dumps(payload, allow_nan=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    js = (
        "window.raceData="
        + raw
        + ";("
        + (ROOT / "bridge.js").read_text()
        + ")({map:raceData.map,quality:window.captureQuality||'high'});"
    )
    html = (
        upstream()
        .read_text()
        .replace(
            "</body>",
            "<style>"
            + CSS
            + '</style><div id="verdict"></div><script>'
            + js
            + (ROOT / "player.js").read_text()
            + "</script></body>",
        )
    )
    (folder / "demo.html").write_text(html)
    (folder / "recording.json").write_text(
        json.dumps(
            dict(
                video_source="live",
                render_error=None,
                viewer="demo.html",
                frames=len(frames),
                mp4="pending",
            )
        )
    )


def video(folder, gpu, fps):
    from playwright.sync_api import sync_playwright
    import imageio_ffmpeg

    folder = Path(folder).resolve()
    with sync_playwright() as pw:
        args = (
            ["--use-angle=vulkan", "--enable-features=Vulkan", "--ignore-gpu-blocklist"]
            if gpu
            else ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
        )
        b = pw.chromium.launch(args=args + ["--disable-dev-shm-usage"])
        page = b.new_page(viewport=dict(width=1280, height=720), offline=True)
        page.on("pageerror", lambda exc: print(exc, flush=True))
        page.add_init_script("window.capture=true;window.captureQuality='mid';")
        page.goto((folder / "demo.html").as_uri())
        page.wait_for_function("!!window.seekRace", polling=100, timeout=90000)
        n = page.evaluate("raceLast")
        print(
            folder,
            n,
            page.evaluate(
                '()=>{const g=game.renderer.getContext();return g.getParameter(g.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL)}'
            ),
            flush=True,
        )
        page.evaluate(
            """()=>{document.getElementById("review").style.display="none"}"""
        )
        pipe = subprocess.Popen(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-y",
                "-f",
                "image2pipe",
                "-framerate",
                str(fps),
                "-vcodec",
                "mjpeg",
                "-i",
                "-",
                "-an",
                "-vcodec",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "3",
                "-movflags",
                "+faststart",
                str(folder / "building.mp4"),
            ],
            stdin=subprocess.PIPE,
        )
        try:
            for i in [*range(0, n, 60 // fps), n]:
                page.evaluate("i=>seekRace(i)", i)
                jpg = page.screenshot(type="jpeg", quality=93)
                if i == 240:
                    (folder / "cover.jpg").write_bytes(jpg)
                pipe.stdin.write(jpg)
                if i % 600 == 0:
                    print(i, flush=True)
            for _ in range(fps * 2):
                pipe.stdin.write(jpg)
        finally:
            pipe.stdin.close()
            rc = pipe.wait()
            b.close()
        if rc:
            raise RuntimeError("ffmpeg")
        (folder / "building.mp4").replace(folder / "race.mp4")
        meta = folder / "recording.json"
        meta.write_text(
            json.dumps(dict(json.loads(meta.read_text()), mp4="race.mp4", fps=fps))
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--video", action="store_true")
    ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--fps", type=int, choices=(10, 12, 15, 20, 30, 60), default=30)
    args = ap.parse_args()
    if not args.video or not (args.folder / "demo.html").exists():
        export(args.folder)
    if args.video:
        video(args.folder, args.gpu, args.fps)
