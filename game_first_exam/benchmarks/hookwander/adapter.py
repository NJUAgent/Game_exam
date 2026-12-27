"""Wander's WebGL scene, driven by relative pointer motion and key transitions."""

from contextlib import ExitStack
import io
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from contracts import Capabilities, Transition
from encoding import png, state_hash
from metric_rules import TARGETS
from runtime_files import URL, validate

HERE = Path(__file__).resolve().parent
VIEWPORT = {"width": 640, "height": 360}
DELTA = r"(?:0|-?(?:[1-9][0-9]{0,2}|1[0-9]{3}|20[0-3][0-9]|204[0-8]))"
KEYS = r"(?:-|(?=[wasdjg])w?a?s?d?j?g?)"
COMMAND = rf"{DELTA} {DELTA} {KEYS} (?:[1-9]|[1-5][0-9]|60)"

# Capture native state for verification only. The agent receives browser pixels.
PROBE = """
checkpoint: () => I,
snapshot: () => {
    const xyz = v => [v.x, v.y, v.z];
    return {
        position: xyz(g.position), velocity: xyz(p.body.velocity),
        quaternion: [...xyz(o.quaternion), o.quaternion.w],
        flags: p.movementFlags, charge: _, checkpoint: I, falls: window.respawns
    };
},
"""
# Audio buffers depend on the device sample rate. Start a separate random
# stream at the boundary between audio setup and terrain construction.
SEED = """
let terrainSeed = 42;
Math.random = () => {
    terrainSeed = (Math.imul(1664525, terrainSeed) + 1013904223) >>> 0;
    return terrainSeed / 4294967296;
};
window.respawns = 0;
"""


def instrument(page):
    changes = {
        "for(var A,D,j": SEED + "for(var A,D,j",
        "{ambient:s,directional:m}": "{" + PROBE + "ambient:s,directional:m}",
        "y&&x&&(P(F.a2)": "y&&x&&(window.respawns++,P(F.a2)",
    }
    for anchor, replacement in changes.items():
        if page.count(anchor) != 1:
            raise ValueError(f"Unexpected Wander page near {anchor}")
        page = page.replace(anchor, replacement)
    marker = "}()</script>"
    if not page.endswith(marker):
        raise ValueError("Missing Wander game closure")
    return page[:-len(marker)] + ";\n" + (HERE / "browser.js").read_text() + marker


def parse(action):
    if type(action) is not str or re.fullmatch(COMMAND, action) is None:
        raise ValueError("Expected relative mouse dx dy, held keys and 1–60 ticks")
    dx, dy, keys, frames = action.split()
    return [int(dx), int(dy), keys, int(frames)]


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.start, self.goal, self.limit = TARGETS[self.family]
        if instance["seed"] != 42 or instance["max_steps"] != self.limit:
            raise ValueError("Invalid course configuration")
        self.steps = 0
        self.history = state_hash([self.family, instance["seed"]])
        page = validate(Path(os.environ.get("HOOKWANDER_PATH", "/opt/hookwander")))
        source = instrument(page.read_text().rstrip())
        starts = json.loads((HERE / "openings.json").read_text())
        prefix = starts["inputs"][:starts["offsets"][self.start]]

        with ExitStack() as stack:
            driver = stack.enter_context(sync_playwright())
            self.browser = driver.chromium.launch(args=[
                "--disable-dev-shm-usage", "--use-angle=swiftshader",
                "--enable-unsafe-swiftshader", "--mute-audio",
            ])
            stack.callback(self.browser.close)
            self.page = self.browser.new_page(viewport=VIEWPORT)
            self.page.route("**/*", lambda route: route.fulfill(body=source, content_type="text/html")
                            if route.request.url == URL else route.abort())
            self.page.add_init_script("window.requestAnimationFrame = () => 0")
            self.page.goto(URL)
            self.page.mouse.click(320, 180)
            self.state = self.page.evaluate("actions => window.playInputs(actions)", [parse(a) for a in prefix])
            if self.state["visited"] != list(range(self.start + 1)) or self.state["falls"]:
                raise RuntimeError("Wrong course opening")
            self.first_frame = self.state["frame"]
            self.capture()
            self.resources = stack.pop_all()

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(True, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": COMMAND, "max_length": 24}}

    def share(self):
        reached = min(self.goal, len(self.state["visited"]) - 1)
        return (reached - self.start) / (self.goal - self.start)

    def success(self):
        return self.share() == 1

    def step(self, action):
        if self.steps >= self.limit or self.success():
            raise ValueError("The course segment has ended")
        before = self.share()
        self.state = self.page.evaluate("action => window.playInputs([action])", parse(action))
        self.steps += 1
        self.history = state_hash([self.history, action])
        self.capture()
        return Transition(self.share() - before, policy_stop=self.success())

    def metrics(self):
        ticks = self.state["hits"][self.start + 1:self.goal + 1]
        return {"family": self.family, "checkpoint_share": self.share(), "falls": self.state["falls"],
                "frames": self.state["frame"] - self.first_frame, "checkpoint": self.state["checkpoint"],
                "hits": [[i, tick - self.first_frame] for i, tick in enumerate(ticks, self.start + 1)]}

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state])

    def capture(self):
        with Image.open(io.BytesIO(self.page.screenshot())) as screenshot:
            self.rgb = np.asarray(screenshot.convert("RGB"))

    def observe(self):
        return {"image_png_base64": png(self.rgb)}

    def frame(self):
        return self.rgb

    def close(self):
        self.resources.close()
