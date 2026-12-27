"""Replay real keyboard and relative mouse input on the pinned WebGL release."""

from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

EXAM = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(EXAM / "benchmarks/hookwander"), str(EXAM / "runtime")]

from adapter import Adapter
from metric_rules import TARGETS

PAGE_SHA256 = "0798e8f4d409720ea514919c75f45e032d4f68e5f89f2d3e5cf41dcb47b7b79f"
KEYS = dict(w="KeyW", a="KeyA", s="KeyS", d="KeyD", j="Space", g="ShiftLeft")

# Call the release's own requestAnimationFrame callback once per frame.
# Start above zero (the loop treats zero as unset). A fixed 1 us offset
# keeps floating point accumulation just above the first tick boundary.
CLOCK = """
let frame = 0, pending;
performance.now = () => frame ? 1000 + frame * (1000/60) + 0.001 : 1000;
window.requestAnimationFrame = callback => { pending = callback; return frame + 1; };
window.advanceFrame = () => {
    const callback = pending;
    pending = undefined;
    frame++;
    callback(performance.now());
    if (window.updates !== frame) throw Error("Unexpected native physics tick count");
    const reached = window.snapshot().checkpoint;
    if (reached === visited.length) {
        visited.push(reached);
        hits.push(frame);
    }
};
window.updates = 0;
window.falls = 0;
window.visited = [0];
window.hits = [0];
"""

# Audio noise consumes a variable number of draws depending on the sample
# rate. Seed only after its initialization, before the game's terrain setup.
SEED = """
let randomState = window.courseSeed;
Math.random = () => {
    randomState = (randomState * 1664525 + 1013904223) >>> 0;
    return randomState / 4294967296;
};
"""

# Read the game's live checkpoint, camera, player and hook after a tick.
PROBE = """
window.snapshot = () => {
    const vector = ({x, y, z}) => [x, y, z];
    const rotation = o.quaternion;
    return {
        frame: window.updates, falls: window.falls, checkpoint: I,
        visited: window.visited, hits: window.hits,
        position: vector(g.position), velocity: vector(p.body.velocity),
        quaternion: [...vector(rotation), rotation.w],
        flags: p.movementFlags, charge: _
    };
},
"""


def reference_html():
    page = Path(os.environ.get("HOOKWANDER_PATH", "/opt/hookwander")) / "page.html"
    source = page.read_bytes()
    assert sha256(source).hexdigest() == PAGE_SHA256
    html = source.decode()
    for anchor, before in (
        ("for(var A,D,j", SEED),
        ("var t=Ur(a);", "window.updates++;"),
        ("y&&x&&(P(F.a2)", "if(y&&x)window.falls++;"),
        ("{ambient:s,directional:m}", PROBE),
    ):
        assert html.count(anchor) == 1, anchor
        html = html.replace(anchor, before + anchor)
    return html


def start(browser, seed):
    page = browser.new_page(viewport={"width": 640, "height": 360})
    page.add_init_script(f"window.courseSeed = {seed};" + CLOCK)
    release = "https://play.js13kgames.com/wander/"
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=reference_html())
               if route.request.url == release else route.abort())
    page.goto(release)
    # Headless Chromium has no OS pointer to capture. Acknowledge the native
    # click request and let the release's pointerlockchange handler enable look.
    page.evaluate("""() => {
        const canvas = document.querySelector("canvas");
        canvas.requestPointerLock = () => {
            Object.defineProperty(document, "pointerLockElement", {value: canvas});
            document.dispatchEvent(new Event("pointerlockchange"));
        };
    }""")
    page.mouse.click(320, 180)
    page.wait_for_function("document.pointerLockElement === document.getElementById('c')",
                           polling=20, timeout=3000)
    page.evaluate("""() => {
        const [animation] = document.querySelector('.t').getAnimations();
        animation.pause();
        animation.currentTime = 0;
        window.titleAnimation = animation;
    }""")
    return page


def advance(page, action, held):
    dx, dy, keys, duration = action.split()
    for key, code in KEYS.items():
        if key in keys and key not in held:
            page.keyboard.down(code)
            held.add(key)
        elif key not in keys and key in held:
            page.keyboard.up(code)
            held.remove(key)
    return page.evaluate("""([dx, dy, ticks]) => {
        document.dispatchEvent(new MouseEvent("mousemove", {movementX: dx, movementY: dy}));
        for (let n = 0; n < ticks; n++) advanceFrame();
        titleAnimation.currentTime = window.updates * 1000 / 60;
        return snapshot();
    }""", [int(dx), int(dy), int(duration)])


def rgb_hash(page):
    with Image.open(BytesIO(page.screenshot())) as image:
        assert image.size == (640, 360)
        return sha256(image.convert("RGB").tobytes()).digest()


def native_trace(browser, seed, route):
    page = start(browser, seed)
    try:
        held = set()
        samples = [(page.evaluate("snapshot()"), rgb_hash(page))]
        for action in route:
            samples.append((advance(page, action, held), rgb_hash(page)))
        return samples
    finally:
        page.close()


def compare(instance, route, samples, expect_win):
    game = Adapter(instance)
    try:
        family = instance["family"]
        first, last, _ = TARGETS[family]
        assert len(route) + 1 == len(samples)
        score = 0
        for step, (expected, pixels) in enumerate(samples):
            context = family, step
            if step:
                change = game.step(route[step - 1])
                progress = (expected["visited"][-1] - first) / (last - first)
                assert math.isclose(change.reward, progress - score, abs_tol=1e-12), context
                assert change.policy_stop == (progress == 1), context
                assert not change.terminated and not change.truncated, context
                score = progress
            for key, value in expected.items():
                assert game.state[key] == value, (context, key, game.state[key], value)
            assert sha256(game.frame().tobytes()).digest() == pixels, (context, "replay")
            observation = game.observe()
            assert set(observation) == {"image_png_base64"}, context
            with Image.open(BytesIO(b64decode(observation["image_png_base64"]))) as image:
                assert image.mode == "RGB" and image.size == (640, 360), context
                assert sha256(image.tobytes()).digest() == pixels, (context, "observation")
            metrics = game.metrics()
            assert metrics["frames"] == expected["frame"] - samples[0][0]["frame"], context
            assert metrics["checkpoint_share"] == score, context
            assert game.success() == (score == 1), context
        assert game.success() == expect_win
        print(f"{family}: {len(route)} actions, {len(samples)} matching images, score {score}", flush=True)
    finally:
        game.close()


def main():
    tasks = {}
    for task in (EXAM / "tasks/hookwander").glob("*-standard"):
        instance = json.loads((task / "tests/instance.json").read_text())
        route = json.loads((task / "solution/route.json").read_text())
        tasks[instance["family"]] = instance, route
    assert set(tasks) == set(TARGETS)
    full, course = tasks["vault"]
    # Walk off the first checkpoint. The fall must respawn the player there,
    # preserve the earned share and allow more input after recovery.
    fall = tasks["ledge"][1] + ["0 0 w 60"] * 3 + ["40 5 dj 12", "0 60 g 12", "-40 -65 - 1"]
    with sync_playwright() as driver:
        browser = driver.chromium.launch(args=[
            "--disable-dev-shm-usage", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        ])
        samples = native_trace(browser, full["seed"], course)
        recovery = native_trace(browser, full["seed"], fall)
        browser.close()

    # Derive all segment boundaries from native crossings, independently
    # of the saved warm-up prefixes and simulator checkpoint counters.
    offsets = {}
    for step, (state, _) in enumerate(samples):
        offsets.setdefault(state["visited"][-1], step)
    assert list(offsets) == list(range(8))
    assert any(state["flags"] & 2048 for state, _ in samples)
    assert recovery[-1][0]["falls"] == 1 and recovery[-1][0]["checkpoint"] == 1
    assert recovery[-1][0]["visited"] == [0, 1]
    compare(full, fall, recovery, False)
    for family, (instance, route) in sorted(tasks.items()):
        assert instance["seed"] == full["seed"]
        first, last, _ = TARGETS[family]
        start_step, end_step = offsets[first], offsets[last]
        assert route == course[start_step:end_step], family
        compare(instance, route, samples[start_step:end_step + 1], True)
    print(f"Native frames: course {samples[-1][0]['frame']}, fall {recovery[-1][0]['frame']}")


if __name__ == "__main__":
    main()
