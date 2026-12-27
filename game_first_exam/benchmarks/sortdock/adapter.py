"""Drive the original desktop A-Frame game with browser mouse and keyboard events."""

from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import io
import os
from pathlib import Path
import re

from contracts import Capabilities, Transition
from encoding import png, state_hash
from metric_rules import MAX_STEPS, STEP_MS, TARGETS
from runtime_files import URL, validate

VIEWPORT = {"width": 800, "height": 500}
POINT = r"[0-7]?[0-9]{1,2} [0-4]?[0-9]{1,2}"
COMMAND = rf"(?:click {POINT}|drag {POINT} {POINT}|walk (?:[ws][ad]?|[ad])|wait)"

# A-Frame generates random object IDs during asynchronous scene construction.
# Give only the inline game script a seeded stream while it creates this level.
# The release has no URL parameter for choosing the starting level.
LEVEL_SETUP = r"""
([seed, level]) => {
    const random = Math.random;
    window.level = level;
    window.restoreRandom = () => { Math.random = random; };
    Math.random = () => {
        const caller = new Error().stack.split('\n')[2];
        if (!caller.includes(location.href + ':')) return random();
        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
        return seed / 4294967296;
    };
}
"""

# Private evidence for reproducibility and verification. The client sees only RGB.
SNAPSHOT = """
() => {
    const camera = document.getElementById("camera");
    const controls = camera.components["wasd-controls"];
    return {
        level, score, done: nb_order_completed, total: nb_orders, seconds: timer_countdown,
        held: in_hand, orders: orders.map(x => x.key),
        boxes: boxs.map((box, i) => {
            const el = document.getElementById("box_" + i);
            return [box.key, el.getAttribute("visible"), el.dataset.width,
                    el.dataset.height, el.dataset.color];
        }),
        position: camera.getAttribute("position"),
        rotation: camera.getAttribute("rotation"),
        velocity: controls ? controls.velocity : null,
        menu: document.getElementById("menu_score").getAttribute("visible")
    };
}
"""


def start_level(page, files, seed, level):
    def serve(route):
        asset = files.get(route.request.url)
        if asset is None:
            route.abort()
        else:
            route.fulfill(path=asset, headers={"Access-Control-Allow-Origin": "*"})

    page.route("**/*", serve)
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    page.clock.install(time=start)
    page.clock.pause_at(start + timedelta(seconds=30))
    page.goto(URL, wait_until="networkidle")
    page.clock.run_for(64)
    page.evaluate(LEVEL_SETUP, [seed, level])
    page.mouse.move(400, 277)
    page.clock.run_for(32)
    page.mouse.click(400, 277)  # Play
    for _ in range(5):
        page.clock.fast_forward(1000)  # One countdown interval, before dispatch.
    page.evaluate("window.restoreRandom()")
    if not page.evaluate("timer_countdown === 120 && orders.length === 4 * level"):
        raise RuntimeError("Native countdown did not complete")


def send_input(page, action):
    command, *args = action.split()
    if command == "click":
        x, y = map(int, args)
        page.mouse.move(x, y)
        page.clock.run_for(32)  # Let the native raycaster update before pressing.
        page.mouse.click(x, y)
        page.clock.run_for(32)
    elif command == "drag":
        x, y, end_x, end_y = map(int, args)
        page.mouse.move(x, y)
        page.clock.run_for(16)
        page.mouse.down()
        page.mouse.move(end_x, end_y)
        page.clock.run_for(16)
        page.mouse.up()
        page.clock.run_for(32)
    elif command == "walk":
        for key in args[0]:
            page.keyboard.down(key)
        page.clock.run_for(STEP_MS)
        for key in args[0]:
            page.keyboard.up(key)
    else:
        page.clock.run_for(STEP_MS)


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.seed, self.level, self.minimum = TARGETS[self.family]
        if instance["seed"] != self.seed or instance["max_steps"] != MAX_STEPS:
            raise ValueError("Incorrect warehouse seed or duration")
        self.limit = instance["max_steps"]
        self.steps = 0
        self.events = []
        self.history = state_hash([self.family, self.seed])
        files = validate(Path(os.environ.get("SORTDOCK_PATH", "/opt/sortdock")))
        from playwright.sync_api import sync_playwright

        with ExitStack() as stack:
            playwright = stack.enter_context(sync_playwright())
            browser = playwright.chromium.launch(
                args=["--disable-dev-shm-usage", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
            )
            stack.callback(browser.close)
            self.page = browser.new_page(viewport=VIEWPORT)
            start_level(self.page, files, self.seed, self.level)
            self.state = self.page.evaluate(SNAPSHOT)
            if self.state["level"] != self.level or self.state["total"] != 4 * self.level:
                raise RuntimeError("Incorrect native level")
            self.capture()
            self.resources = stack.pop_all()

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(True, "text").to_dict(),
            "action_schema": {"type": "string", "pattern": COMMAND, "max_length": 32},
        }

    def success(self):
        return self.state["done"] == self.state["total"] and self.state["score"] >= self.minimum

    def finished(self):
        return self.state["seconds"] == 0 or self.state["done"] == self.state["total"]

    def step(self, action):
        if self.finished() or self.steps >= self.limit:
            raise ValueError("Level is over")
        if not isinstance(action, str) or not re.fullmatch(COMMAND, action):
            raise ValueError("Expected a mouse, movement or wait command")
        previous = self.state["score"]
        send_input(self.page, action)
        self.steps += 1
        self.history = state_hash([self.history, action])
        self.state = self.page.evaluate(SNAPSHOT)
        reward = self.state["score"] - previous
        if reward:
            self.events.append([self.steps, reward])
        self.capture()
        return Transition(reward, self.finished())

    def metrics(self):
        return {
            "family": self.family,
            "win": int(self.success()),
            "dock_events": [event.copy() for event in self.events],
            **{key: self.state[key] for key in ("done", "total", "score", "seconds")},
        }

    def fingerprint(self):
        return state_hash([self.history, self.steps, self.state])

    def capture(self):
        import numpy as np
        from PIL import Image
        with Image.open(io.BytesIO(self.page.screenshot())) as screenshot:
            self.rgb = np.asarray(screenshot.convert("RGB"))

    def observe(self):
        return {"image_png_base64": png(self.rgb)}

    def frame(self):
        return self.rgb

    def close(self):
        self.resources.close()
