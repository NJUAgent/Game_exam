"""Encode a fixed simulation-time 3D replay using offline Chromium."""

import argparse
import base64
import math
import subprocess
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright


def convert(html, out, fps=24, start=0, end=None, focus=None, mode=None):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"]
        )
        page = browser.new_page()
        page.on("pageerror", lambda e: print(e, flush=True))
        page.on(
            "console",
            lambda m: print(m.text[:180], flush=True) if m.type == "error" else None,
        )
        page.route("http://**/*", lambda route: route.abort())
        page.route("https://**/*", lambda route: route.abort())
        page.goto(html.resolve().as_uri() + "?capture")
        page.wait_for_function("window.ready3d===true", timeout=45000)
        if mode:
            page.select_option("#mode", mode)
        if focus is not None:
            page.select_option("#focus", str(focus))
        limit = int(page.locator("#seek").get_attribute("max"))
        stop = math.ceil(fps * limit / 100) + 1
        if end is not None:
            stop = min(stop, end)
        if not 0 <= start < stop:
            raise ValueError("invalid frame range")
        proc = subprocess.Popen(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-y",
                "-framerate",
                str(fps),
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-i",
                "-",
                "-vcodec",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "19",
                "-movflags",
                "+faststart",
                str(out),
            ],
            stdin=subprocess.PIPE,
        )
        try:
            for i in range(max(start - 10, 0), stop):
                frame = page.evaluate("t=>window.poseAt(t)", 100 * i / fps)
                if i >= start:
                    proc.stdin.write(base64.b64decode(frame.split(",")[1]))
                if i % 100 == 0:
                    print(i, stop, flush=True)
        finally:
            proc.stdin.close()
            status = proc.wait()
            browser.close()
        if status:
            raise RuntimeError("3D encoder failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("html", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int)
    p.add_argument("--focus", type=int)
    p.add_argument("--mode", choices=["Chase", "Far", "Cockpit", "Orbit"])
    convert(**vars(p.parse_args()))
