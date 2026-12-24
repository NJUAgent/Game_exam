"""Upstream 3D six-car race. Only a monochrome outline and native player pixels are public."""

import base64, hashlib, io, json, os, time
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from contracts import Transition
from metric_rules import metrics, hardware, terminal_status

ROOT = Path(__file__).resolve().parent
ZERO = 0
HTML_SHA = "8765c7eee4cd33e00fa4265d22b1e961852189dffdf27ecb42f76148a3934eff"


def upstream():
    path = Path(os.getenv("QQSPEED_HTML", ROOT / "upstream.html")).resolve()
    if hashlib.sha256(path.read_bytes()).hexdigest() != HTML_SHA:
        raise ValueError("upstream mismatch")
    return path


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def action(a):
    if type(a) != int or not 0 <= a <= 255:
        raise ValueError("key mask")
    return a


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        self.path = upstream()
        self.pw = sync_playwright().start()
        try:
            self.browser = self.pw.chromium.launch(args=[
                "--disable-dev-shm-usage", "--use-angle=vulkan",
                "--enable-features=Vulkan", "--ignore-gpu-blocklist",
            ])
            self.page = None
            self.renderer = None
            self.restart()
        except BaseException:
            self.close()
            raise

    def restart(self, *, fast=False):
        # Only tape-only trials can reuse a scene. New visual trials get new
        # browser storage, UI, timers, camera, random stream and WebGL context.
        self.ticks = self.resets = self.views = 0
        self.render_s = self.driver_s = self.step_s = 0.0
        self.status = "running"
        self.cache = self.failure = None
        self.laps = []
        if self.page is None or not fast:
            if self.page is not None:
                self.page.close()
            self.page = self.browser.new_page(
                viewport=dict(width=960, height=540), offline=True
            )
            self.capture = self.page.context.new_cdp_session(self.page)
            arg = json.dumps(dict(map=self.instance["family"], quality="low"))
            self.page.add_init_script(
                "(" + (ROOT / "bridge.js").read_text() + ")(" + arg + ")"
            )
            self.page.set_default_timeout(150000)
            self.page.goto(self.path.as_uri())
            self.page.wait_for_function(
                "window.game?.track && !window.game.loading && window.game.racers.length===6",
                polling=60,
            )
        backend = self.page.evaluate("""() => {
          const gl = game.renderer.getContext();
          const ext = gl.getExtension('WEBGL_debug_renderer_info');
          return ext && !gl.isContextLost() && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
        }""")
        if not hardware(backend) or self.renderer not in (None, backend):
            raise RuntimeError("NVIDIA Vulkan renderer unavailable or changed")
        self.renderer = backend
        init = self.page.evaluate("qqStart()")
        self.row, self.outline, self.length = init["row"], init["outline"], init["length"]
        self.road = dict(map=self.instance["family"], fields=init["fields"],
                         length=self.length, html=HTML_SHA, grid=init["grid"])

    def timing(self):
        return dict(renderer=self.renderer, views=self.views, render_s=self.render_s,
                    advance_s=self.step_s, driver_s=self.driver_s, failure=self.failure)

    def fast_tape(self, actions, stop):
        # Input was validated as a whole before resetting. No per-tick state crosses
        # the browser boundary. This path is never used for official recording.
        while self.status == "running" and not stop():
            start = time.monotonic()
            next_tick = min(self.ticks + 2048, self.instance["max_steps"])
            batch = actions[self.ticks:next_tick]
            batch += [0] * (next_tick - self.ticks - len(batch))
            count, row = self.page.evaluate("a => qqStep(a, true)", batch)
            self.step_s += time.monotonic() - start
            if not 1 <= count <= len(batch) or None in row:
                raise RuntimeError("invalid fast simulation step")
            self.ticks += count
            self.row = row
            self._terminal()

    def _terminal(self):
        self.status = terminal_status(
            self.row[12], self.row[38], self.ticks, self.instance["max_steps"]
        )

    def spec(self):
        return dict(
            action_schema=dict(
                type="string",
                pattern="(?:[0-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-5])",
                max_length=3,
            ),
            capabilities=self.instance["capabilities"],
            adapter_version=self.instance["adapter_version"],
            hz=60,
        )

    def fingerprint(self):
        return digest([self.road, self.ticks, self.row])

    def advance(self, batch, sink=None):
        if (
            self.status != "running"
            or not isinstance(batch, list)
            or not 1 <= len(batch) <= 512
        ):
            raise ValueError("invalid batch")
        batch = list(map(action, batch))
        self.cache = None
        start = time.monotonic()
        rows = json.loads(self.page.evaluate("a=>qqStep(a)", batch))
        self.step_s += time.monotonic() - start
        for a, row in zip(batch, rows):
            if None in row:
                raise RuntimeError("nonfinite state")
            self.ticks += 1
            if row[8] > max(self.row[8], 0):
                self.laps.append(self.ticks - 181)
            self.row = row
            self.resets += int(row[30])
            self._terminal()
            if sink:
                sink(self, a)

    def step(self, action):
        if (
            not isinstance(action, str)
            or not action.isdecimal()
            or str(int(action)) != action
        ):
            raise ValueError("mask")
        self.advance([int(action)])
        return Transition(0.0, self.success(), False)

    def screenshot(self):
        if self.cache is None:
            start = time.monotonic()
            self.page.evaluate("qqDraw()")
            # Capture the full compositor surface, including the native HUD.
            # Speed changes PNG compression only. Driver resize stays in Pillow.
            reply = self.capture.send(
                "Page.captureScreenshot",
                {"format": "png", "optimizeForSpeed": True},
                timeout=90000,
            )
            self.cache = base64.b64decode(reply["data"], validate=True)
            self.render_s += time.monotonic() - start
            self.views += 1
        return self.cache

    def image(self):
        return Image.open(io.BytesIO(self.screenshot())).convert("RGB")

    def observe(self):
        out = dict(tick=self.ticks, done=self.status != "running", status=self.status)
        if out["done"]:
            m = self.metrics()
            out.update(
                place=m["place"],
                finish_time_s=m["finish_time_s"],
                progress=m["progress"],
            )
        return out

    def frame(self):
        import numpy as np

        return np.array(self.image())

    def success(self):
        return self.status == "finished"

    def metrics(self):
        return metrics(
            self.status, self.ticks, self.row, self.length, self.laps, self.resets
        )

    def close(self):
        if hasattr(self, "browser"):
            self.browser.close()
        self.pw.stop()
