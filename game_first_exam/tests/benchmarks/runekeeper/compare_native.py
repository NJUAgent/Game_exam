"""Compare raw mouse events on the pinned page with the same actions through the adapter."""

import hashlib
import json
import os
from pathlib import Path
import re
import sys

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
EXAM = HERE.parents[2]
sys.path[:0] = [str(EXAM / "benchmarks/runekeeper"), str(EXAM / "runtime")]

from adapter import Adapter
from metric_rules import TARGETS

SHA256 = "49c296e829a61627350485fe647d462b441e330446e0d49043ef7685ac9804ad"


# The actual frame callback receives a 60 Hz timestamp. Timer callbacks run
# before the first frame at or beyond their due time. The audio module is omitted.
CLOCK = """
const innerWidth = 800, innerHeight = 1100, window = new EventTarget();
let clock = 0, pending = [], nextFrame;
const requestAnimationFrame = fn => nextFrame = fn;
const setTimeout = (fn, ms) => pending.push({at: clock + ms, fn});
const Math = Object.create(globalThis.Math);
Math.random = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296);
"""


def page_source(page):
    if hashlib.sha256(page.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected Runekeeper release")
    source = re.split(r"<script[^>]*>", page.read_text())[-1].split("</script>")[0]
    # Keep the complete board, animation loop, classifier and event handlers.
    source = source.removeprefix("(()=>{").split(",function(){audioCtx=new AudioContext", 1)[0]
    # Expose read-only positions and counters without changing the logic.
    source = source.replace("getX:()=>I,getY:()=>t", "getX:()=>I,getY:()=>t,stats:()=>[u,H]")
    source = source.replace("getX:()=>h,getY:()=>o", "getX:()=>h,getY:()=>o,pickup:[r,m]")
    source = source.replace("getX:()=>t,getY:()=>a", "getX:()=>t,getY:()=>a,position:()=>[s,f]")
    return CLOCK + source + ";\n" + (HERE / "native.js").read_text()


def reference(seed, route):
    page = Path(os.environ.get("RUNEKEEPER_PATH", "/opt/runekeeper")) / "page.html"
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        tab = browser.new_page(viewport={"width": 800, "height": 1100})
        tab.set_content("<!doctype html><link><canvas></canvas>")
        native = tab.evaluate("([seed, route]) => {" + page_source(page) + "}", [seed, route])
        browser.close()
        return native


def compare(instance, route):
    native = reference(instance["seed"], route)
    game = Adapter(instance)
    try:
        assert game.state == native["states"][0]
        _, score, health = TARGETS[game.family]
        for i, request in enumerate(route, 1):
            transition = game.step(json.dumps(request))
            state = native["states"][i]
            assert game.state == state, (game.family, i)
            assert game.gesture == native["recognized"][i]
            won = state["score"] >= score and state["health"] >= health
            assert transition.reward == int(won)
            assert transition.policy_stop == (won or 0 < state["health"] < health)
            assert transition.terminated == (state["health"] == 0)
        print(game.family, len(route), game.metrics(), flush=True)
    finally:
        game.close()


if __name__ == "__main__":
    for task in sorted((EXAM / "tasks/runekeeper").glob("*-standard")):
        instance = json.loads((task / "tests/instance.json").read_text())
        compare(instance, json.loads((task / "solution/route.json").read_text()))
        if instance["family"] == "spark":
            compare(instance, [{"stroke": [[200, 900], [201, 902]], "frames": 3},
                               {"stroke": [], "frames": 180}])
