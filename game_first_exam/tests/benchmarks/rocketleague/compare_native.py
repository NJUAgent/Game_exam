"""Replay the review inputs on a raw GameWorld page and the continuous match.

Run in the simulator image with game_first_exam mounted at /bench:
python /bench/tests/benchmarks/rocketleague/compare_native.py
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "benchmarks/rocketleague"), str(ROOT / "runtime")]
from adapter import Adapter


def raw_match(browser):
    """Open the pinned single-player page without the task's adapter or reset logic."""
    page = browser.new_page(viewport={"width": 1024, "height": 384})
    assets = Path("/srv/game").resolve()

    def serve(route):
        url = urlsplit(route.request.url)
        path = (assets / unquote(url.path).lstrip("/")).resolve()
        if url.netloc == "pitch.test" and url.path == "/index.html":
            route.fulfill(content_type="text/html", body="<!doctype html>")
        elif url.netloc == "pitch.test" and path.is_relative_to(assets) and path.is_file():
            route.fulfill(path=path)
        else:
            route.abort()

    page.route("**/*", serve)
    page.add_init_script("sessionStorage.setItem('__gameworld_seed_25_rocket-league-2d', '42')")
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    page.clock.install(time=start)
    page.clock.pause_at(start + timedelta(seconds=1))
    page.goto("http://pitch.test/index.html?player=1", wait_until="networkidle")
    page.clock.run_for(page.evaluate("16 - performance.now() % 16"))
    page.clock.set_system_time(start + timedelta(seconds=1, milliseconds=42 - 16))
    page.set_content((assets / "index.html").read_text(), wait_until="networkidle")
    for _ in range(2500):
        page.clock.run_for(16)
        state = page.evaluate("window.gameAPI?.getState()")
        if state and state["is_actionable"] and state["game_state"]["environment"]["room_name"] == "rm_game":
            return page, state
    raise AssertionError("Native game did not start")


def compare(command, keys, steps):
    task = ROOT / "tasks/rocketleague/rocketleague-limited-boost-i01-standard"
    config = json.loads((task / "tests/instance.json").read_text())
    game = Adapter(config, Path("/srv"))
    try:
        assert game.fingerprint() == config["initial_state_sha256"]
        raw, state = raw_match(game.browser)
        opening_page = game.page
        game.page.evaluate("""() => {
            window.spaces = 0;
            addEventListener("keydown", event => {
                if (event.code === "Space") window.spaces++;
            }, true);
        }""")
        for step in range(steps + 1):
            if step:
                for key in keys:
                    raw.keyboard.down(key)
                raw.clock.run_for(160)
                for key in reversed(keys):
                    raw.keyboard.up(key)
                before = state["metrics"]
                state = raw.evaluate("gameAPI.getState()")
                score = state["metrics"]
                result = game.step(command)
                assert result.reward == ((score["goals_for"] - before["goals_for"])
                                         - (score["goals_against"] - before["goals_against"]))
                assert result.terminated == state["terminal"]["isTerminal"]
                assert not result.policy_stop and not result.truncated
            assert game.page is opening_page and game.state["seed"] == 42 and not game.done()
            for field in ("seed", "game_state", "metrics", "terminal"):
                assert state[field] == game.state[field], (command, step, field, state[field], game.state[field])
            print(json.dumps({"action": command, "step": step, "seed": state["seed"],
                              "score": [state["metrics"]["goals_for"], state["metrics"]["goals_against"]],
                              "terminal": state["terminal"], "native_match": True}))
        assert game.page.evaluate("window.spaces") == (steps if "Space" in keys else 0)
    finally:
        game.close()


if __name__ == "__main__":
    compare("right", ["d"], 45)
    compare("boost_left", ["a", "Space"], 21)
