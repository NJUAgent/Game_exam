"""Trusted browser for a single lap. Neither scripts nor URLs come from submissions."""

import io
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import sync_playwright

WIDTH, HEIGHT = 960, 540


def same_state(actual, expected):
    # V8 on Chromium and Node can round the last bits differently.
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and expected.keys() == actual.keys()
            and all(same_state(actual[k], v) for k, v in expected.items())
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(same_state(a, b) for a, b in zip(actual, expected))
        )
    if type(expected) in (int, float):
        return type(actual) in (int, float) and math.isclose(
            actual, expected, rel_tol=1e-9, abs_tol=1e-7
        )
    return actual == expected


class ScreenError(RuntimeError):
    """Trusted rendering failed before a driver received its observation."""


class Screen:
    """Keep the browser, Playwright dispatch and teardown on a single owner thread."""

    def __init__(self, family):
        self.worker = ThreadPoolExecutor(max_workers=1)
        try:
            self.worker.submit(self._open, family).result()
        except BaseException:
            self.worker.shutdown()
            raise

    def _open(self, family):
        self.payload = ZipFile(Path(__file__).with_name("screen.zip"))
        self.runtime = self.browser = None
        try:
            self.runtime = sync_playwright().start()
            self.browser = self.runtime.chromium.launch(
                args=[
                    "--enable-unsafe-swiftshader",
                    "--use-angle=swiftshader",
                    "--disable-dev-shm-usage",
                ],
                timeout=90000,
            )
            self.page = self.browser.new_page(
                viewport={"width": WIDTH, "height": HEIGHT}, service_workers="block"
            )
            self.page.route("**/*", self._asset)
            self.page.goto(
                "http://driftline.test/?renderer=webgl2&track=" + family, timeout=90000
            )
            self.page.wait_for_function("!!window.drawRace", timeout=90000)
        except BaseException:
            self._close()
            raise

    def _asset(self, route):
        url = urlsplit(route.request.url)
        path = url.path.lstrip("/") or "index.html"
        if url.netloc != "driftline.test" or path not in self.payload.NameToInfo:
            route.abort()
            return
        mime = {".js": "text/javascript", ".html": "text/html", ".css": "text/css"}
        route.fulfill(
            body=self.payload.read(path),
            content_type=mime.get(Path(path).suffix, "application/octet-stream"),
        )

    def image(self, pending, state):
        return self.worker.submit(self._draw, pending, state).result()

    def _draw(self, pending, state):
        # Only validated data crosses the bridge. Check synchronization before returning pixels.
        actual = self.page.evaluate("actions => window.drawRace(actions)", pending)
        if not same_state(actual, state):
            raise RuntimeError(
                "native camera and physics disagree at tick " + str(state["tick"])
            )
        data = self.page.screenshot(type="png", timeout=30000)
        return Image.open(io.BytesIO(data)).convert("RGB")

    def close(self):
        try:
            self.worker.submit(self._close).result()
        finally:
            self.worker.shutdown()

    def _close(self):
        try:
            if self.browser:
                self.browser.close()
        finally:
            if self.runtime:
                self.runtime.stop()
            self.payload.close()
