"""Compare a clean browser page with the simulator after each physical input."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys

EXAM = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(EXAM / "benchmarks/sortdock"), str(EXAM / "runtime")]

from adapter import Adapter, LEVEL_SETUP, SNAPSHOT, VIEWPORT
from runtime_files import URL, validate


def raw_page(browser, seed, level):
    files = validate(Path(os.environ.get("SORTDOCK_PATH", "/opt/sortdock")))
    page = browser.new_page(viewport=VIEWPORT)

    def respond(route):
        if route.request.url in files:
            route.fulfill(path=files[route.request.url], headers={"Access-Control-Allow-Origin": "*"})
        else:
            route.abort()

    page.route("**/*", respond)
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    page.clock.install(time=base)
    page.clock.pause_at(base + timedelta(seconds=30))
    page.goto(URL, wait_until="networkidle")
    page.clock.run_for(64)
    page.evaluate(LEVEL_SETUP, [seed, level])
    page.mouse.move(400, 277)
    page.clock.run_for(32)
    page.mouse.click(400, 277)
    for _ in range(5):
        page.clock.fast_forward(1000)
    page.evaluate("window.restoreRandom()")
    return page


def apply_mouse(page, action):
    command, *pixels = action.split()
    x, y, *end = map(int, pixels)
    page.mouse.move(x, y)
    if command == "drag":
        page.clock.run_for(16)
        page.mouse.down()
        page.mouse.move(*end)
        page.clock.run_for(16)
        page.mouse.up()
    else:
        page.clock.run_for(32)
        page.mouse.down()
        page.mouse.up()
    page.clock.run_for(32)


def compare(family, rejected=False):
    task = EXAM / "tasks/sortdock" / f"sortdock-{family}-i01-standard"
    config = json.loads((task / "tests/instance.json").read_text())
    moves = json.loads((task / "solution/route.json").read_text())
    if rejected:
        assert family == "inbound"
        moves[3:3] = ["click 400 360"] * 3
    game = Adapter(config)
    try:
        page = raw_page(game.page.context.browser, game.seed, game.level)
        assert page.evaluate(SNAPSHOT) == game.state
        assert game.fingerprint() == config["initial_state_sha256"]
        score = 0
        for step, move in enumerate(moves, 1):
            apply_mouse(page, move)
            result = game.step(move)
            raw = page.evaluate(SNAPSHOT)
            assert game.state == raw, (step, move, raw, game.state)
            assert result.reward == raw["score"] - score
            assert result.terminated == raw["menu"]
            score = raw["score"]
            print(f"{family} step={step} move={move} score={score} done={raw['done']} "
                  f"seconds={raw['seconds']} terminal={result.terminated}")
        assert game.finished() and game.success() != rejected
    finally:
        game.close()


if __name__ == "__main__":
    for name in sys.argv[1:] or ["inbound"]:
        compare(name)
        if name == "inbound":
            compare(name, rejected=True)
