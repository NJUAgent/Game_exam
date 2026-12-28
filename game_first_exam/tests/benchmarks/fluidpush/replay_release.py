"""Replay a recorded trial with the release's mouse listeners and raw RGBA readback."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import sys

import quickjs

EXAM = Path(__file__).resolve().parents[3]
BENCH = EXAM / "benchmarks/fluidpush"
sys.path[:0] = [str(BENCH), str(EXAM / "runtime")]

from encoding import state_hash
from flow import invoke, read_surface
from metric_rules import LEVELS
from runtime_files import validate


# Use the same GL context and DOM stubs as the adapter, but bypass advance()
# and its reduced green-channel readback. Call the page's event handlers.
MOUSE = """
const listeners = {};
const canvas = document.createElement("canvas");
canvas.addEventListener = (name, handler) => {listeners[name] = handler};
canvas.getContext = () => new Proxy(webgl, {
    get(gl, name) {
        if (name === "readPixels") {
            return (x, y, w, h, format, type, data) => data.set(JSON.parse(rawPixels()));
        }
        return gl[name];
    }
});
// A native mousedown removes the first three levels' SVG pointer hints.
const element = () => ({...dummy(), parentNode:dummy()});
document.createElement = tag => tag === "canvas" ? canvas : element();
document.createElementNS = element;
function replay(x, y, dx, dy) {
    const mouse = (name, i) => listeners[name]({clientX:x+i*dx, clientY:256-y-i*dy});
    mouse("mousemove", -1);
    mouse(dx || dy ? "mousedown" : "mouseup", 0);
    for (let i = 0; i < 4; ++i) {
        if (i) mouse("mousemove", i);
        frame();
    }
    mouse("mouseup", 3);
    return JSON.stringify([board.cF, board.lE, board.dC]);
}
"""


def replay(directory):
    final = json.loads((directory / "final.json").read_text())
    family = final["metrics"]["family"]
    level = LEVELS[family]
    config = EXAM / "tasks/fluidpush" / f"fluidpush-{family}-i01-standard/tests/instance.json"
    instance = json.loads(config.read_text())
    history = state_hash([family, instance["seed"]])
    page = validate(Path(os.environ.get("FLUIDPUSH_PATH", "/opt/fluidpush")))
    source = re.split(r"<script[^>]*>", page.read_text())[-1].split("</script>")[0]
    js = quickjs.Context()
    js.add_callable("invoke", invoke)

    def raw_pixels():
        nonlocal rgba
        rgba = read_surface(256)
        return json.dumps(list(rgba))

    rgba = None
    js.add_callable("rawPixels", raw_pixels)
    js.eval((BENCH / "host.js").read_text())
    js.eval(MOUSE)
    js.eval(source.replace("g.loadLevel=", "globalThis.board=g;g.loadLevel="))
    js.eval(f"board.loadLevel({level})")

    steps = [json.loads(line) for line in (directory / "episode.jsonl").read_text().splitlines()]
    moves = [entry for entry in steps if entry["event"] == "step"]
    if (final["steps"] != len(moves) or final["seed"] != instance["seed"]
            or final["initial_state_sha256"] != instance["initial_state_sha256"]):
        raise ValueError("Trial length or seed differs from recorded input")
    opening = {"action": "wait", "state_sha256": instance["initial_state_sha256"], "reward": 0}
    for i, step in enumerate([opening, *moves]):
        action = step["action"]
        if i:
            history = state_hash([history, action])
        drag = [0] * 4 if action == "wait" else list(map(int, action.split(",")))
        rgba = None
        won, end, destination = json.loads(js.eval(f"replay(...{drag})"))
        pixels = [[p % 256, p // 256] for p, (r, g, b) in enumerate(
            zip(rgba[::4], rgba[1::4], rgba[2::4])) if g > r and g > b]
        goal = [128 + 108.8 * coord for coord in destination]
        state = {
            "goal": goal, "won": won, "end": end, "pixels": pixels, "count": len(pixels),
            "gap": round(min((math.dist(q, goal) for q in pixels), default=400)),
            "center": [round(sum(axis) / len(pixels)) for axis in zip(*pixels)] if pixels else [0, 0],
        }
        if state_hash([history, i, level, state]) != step["state_sha256"]:
            raise ValueError(f"{family} step {i}: native state differs")
        if int(won) != step["reward"] or (end and i != len(moves)):
            raise ValueError(f"{family} step {i}: reward or termination differs")
    if final["success"] != won or final["terminated"] != end or final["return"] != int(won):
        raise ValueError("Terminal result differs")
    print(f"{family} seed={final['seed']} matched opening + {len(moves)} steps, "
          f"terminated={end}, reward={int(won)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Trial data with final.json and episode.jsonl")
    replay(parser.parse_args().directory)
