"""Compare the Act 1 review trace against a raw GameWorld page.

Run in the simulator image with game_first_exam mounted at /bench:
python /bench/tests/benchmarks/vex3/compare_native.py
"""
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "benchmarks/vex3"), str(ROOT / "runtime")]
from adapter import Adapter


def raw_act(browser):
    """Load an independent page and leave the native Phaser accumulator untouched."""
    page = browser.new_page(viewport={"width": 800, "height": 600})
    assets = Path("/srv/game").resolve()

    def serve(route):
        url = urlsplit(route.request.url)
        path = (assets / unquote(url.path).lstrip("/")).resolve()
        if url.netloc == "vex.test" and url.path == "/index.html":
            route.fulfill(content_type="text/html", body="<!doctype html>")
        elif url.netloc == "vex.test" and path.is_relative_to(assets) and path.is_file():
            route.fulfill(path=path)
        else:
            route.abort()

    page.route("**/*", serve)
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    page.clock.install(time=start)
    page.clock.pause_at(start + timedelta(seconds=1))
    page.goto("http://vex.test/index.html?level=1", wait_until="domcontentloaded")
    page.clock.run_for(page.evaluate("16 - performance.now() % 16") + 8)
    page.clock.set_system_time(start + timedelta(seconds=1))
    page.set_content((assets / "index.html").read_text(), wait_until="networkidle")
    for _ in range(1000):
        page.clock.run_for(16)
        for _ in range(400):
            if not page.evaluate("Boolean(window.__vex3Game?.load?.isLoading)"):
                break
            page.wait_for_timeout(50)
        else:
            raise AssertionError("Loading never finished")
        state = page.evaluate("window.gameAPI?.getState()")
        if state and state["is_actionable"] and str(state["game_state"]["level"]) == "1":
            break
    else:
        raise AssertionError("Act 1 did not open")
    for _ in range(120):
        player = state["game_state"]["player"]
        if player and player["state"] == "0" and player["vx"] == player["vy"] == 0:
            return page, state
        page.clock.run_for(16)
        state = page.evaluate("gameAPI.getState()")
    raise AssertionError("Act 1 did not settle")


def compare():
    task = ROOT / "tasks/vex3/vex3-act-one-i01-standard"
    config = json.loads((task / "tests/instance.json").read_text())
    game = Adapter(config, Path("/srv"))
    try:
        assert game.fingerprint() == config["initial_state_sha256"]
        raw, state = raw_act(game.page.context.browser)
        raw_phase = raw.evaluate("window.__vex3Game._deltaTime")
        assert math.isclose(raw_phase, game.page.evaluate("window.__vex3Game._deltaTime"))
        for step in range(40):
            if step:
                raw.keyboard.down("ArrowRight")
                for _ in range(4):
                    raw.clock.run_for(16)
                    state = raw.evaluate("gameAPI.getState()")
                    if state["metrics"]["deaths"] or state["terminal"]["isTerminal"]:
                        break
                raw.keyboard.up("ArrowRight")
                result = game.step("right")
                assert result.terminated == state["terminal"]["isTerminal"]
                assert result.policy_stop == bool(state["metrics"]["deaths"])
                assert result.reward == 0 and not result.truncated
            assert state["seed"] == game.state["seed"] == 42
            for key in ("terminal", "game_state", "metrics"):
                assert state[key] == game.state[key], (step, key, state[key], game.state[key])
            x = state["game_state"]["player"]["x"]
            if step == 3:
                assert math.isclose(x, 361.85)
            print(json.dumps({"step": step, "opening_phase_ms": raw_phase, "raw_x": x,
                              "exam_x": game.state["game_state"]["player"]["x"],
                              "native_score": state["metrics"]["primary_score"],
                              "deaths": state["metrics"]["deaths"],
                              "progress": game.progress(), "terminal": state["terminal"]}))
            if game.done():
                break
        assert game.metrics()["deaths"] == 1 and game.progress() == 0
    finally:
        game.close()


if __name__ == "__main__":
    compare()
