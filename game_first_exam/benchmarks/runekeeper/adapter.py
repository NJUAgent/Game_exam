"""Run the pinned browser release with mouse input and its native glyph classifier."""
import base64
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import TARGETS, qualifies
from runtime_files import validate

# Advance original animation and timer callbacks in simulation time.
CLOCK = """
const innerWidth = 800, innerHeight = 1100, window = new EventTarget();
let clock = 0, pending = [], nextFrame;
const requestAnimationFrame = fn => nextFrame = fn;
const setTimeout = (fn, ms) => pending.push({at: clock + ms, fn});
const Math = Object.create(globalThis.Math);
Math.random = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296);
"""


def controller(page):
    source = re.split(r"<script[^>]*>", page.read_text())[-1].split("</script>")[0]
    # Keep the complete board, animation loop, classifier and event handlers.
    source = source.removeprefix("(()=>{").split(",function(){audioCtx=new AudioContext", 1)[0]
    # Expose read-only positions and counters without changing the logic.
    source = source.replace("getX:()=>I,getY:()=>t", "getX:()=>I,getY:()=>t,stats:()=>[u,H]")
    source = source.replace("getX:()=>h,getY:()=>o", "getX:()=>h,getY:()=>o,pickup:[r,m]")
    source = source.replace("getX:()=>t,getY:()=>a", "getX:()=>t,getY:()=>a,position:()=>[s,f]")
    bridge = Path(__file__).with_name("input.js").read_text()
    return "(seed) => {" + CLOCK + source + ";\n" + bridge + "}"


# The public server rejects malformed requests before charging a step.
_X = r"(?:0|[1-9][0-9]?|[1-7][0-9]{2})"
_Y = r"(?:0|[1-9][0-9]{0,2}|10[0-9]{2})"
_POINT = rf"\[\s*{_X}\s*,\s*{_Y}\s*\]"
_PATH = rf'"stroke"\s*:\s*\[\s*(?:{_POINT}(?:\s*,\s*{_POINT}){{0,95}})?\s*\]'
_FRAMES = r'"frames"\s*:\s*(?:[1-9]|[1-9][0-9]|1[0-7][0-9]|180)'
ACTION = rf"\s*\{{\s*(?:{_PATH}\s*,\s*{_FRAMES}|{_FRAMES}\s*,\s*{_PATH})\s*\}}\s*"


def parse_stroke(action):
    if not isinstance(action, str) or not re.fullmatch(ACTION, action):
        raise ValueError("Expected a JSON stroke")
    return json.loads(action)


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.seed = instance["seed"]
        self.minimum = TARGETS[self.family][2]
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("RUNEKEEPER_PATH", "/opt/runekeeper")))
        # Keep all Playwright calls on one thread even when HTTP is served on another.
        # Chromium and the recorder size their thread pools from the host CPU
        # count. The simulator has one CPU and a shared 128-thread limit.
        if hasattr(os, "sched_getaffinity"):
            os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
        self.worker = ThreadPoolExecutor(max_workers=1)
        try:
            self.worker.submit(self._start).result()
        except Exception:
            self.worker.shutdown()
            raise

    def _start(self):
        self.runtime = sync_playwright().start()
        self.browser = None
        try:
            self.browser = self.runtime.chromium.launch(args=["--disable-dev-shm-usage"])
            page = self.browser.new_page(viewport={"width": 800, "height": 1100})
            page.set_content("<!doctype html><link><canvas></canvas>")
            self.advance = page.evaluate_handle(controller(self.page), self.seed)
            # One frame paints the opening board before the first mouse event.
            self._advance({"stroke": [], "frames": 1})
        except Exception:
            self._stop()
            raise

    def _advance(self, request):
        view = self.advance.evaluate("(step, input) => step(input)", request)
        self.state = view["state"]
        self.gesture = view["gesture"]
        self.png = view["png"]

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(True, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION, "max_length": 3072}}

    def success(self):
        return qualifies(self.state, self.family)

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.state["health"] < self.minimum else "PLAY")
        return {**deepcopy(self.state), "status": status, "gesture": self.gesture, "image_png_base64": self.png}

    def step(self, action):
        if self.steps >= self.limit or self.success() or self.state["health"] < self.minimum:
            raise ValueError("Closed episode")
        request = parse_stroke(action)
        self.worker.submit(self._advance, request).result()
        self.steps += 1
        self.history = state_hash([self.history, request])
        return Transition(int(self.success()), terminated=self.state["health"] <= 0,
                          policy_stop=self.success() or 0 < self.state["health"] < self.minimum)

    def metrics(self):
        return {"family": self.family, "win": int(self.success()),
                "health": self.state["health"], "score": self.state["score"]}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.seed, self.state])

    def frame(self):
        with Image.open(BytesIO(base64.b64decode(self.png))) as image:
            return np.asarray(image.convert("RGB"))

    def close(self):
        try:
            self.worker.submit(self._stop).result()
        finally:
            self.worker.shutdown()

    def _stop(self):
        if self.browser:
            self.browser.close()
        self.runtime.stop()
