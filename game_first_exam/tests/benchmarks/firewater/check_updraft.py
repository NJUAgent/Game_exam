"""Replay the level 3 reference with two different wind phases at first input."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
from unittest.mock import patch

from playwright.sync_api._generated import Clock

EXAM = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(EXAM / "benchmarks/firewater"), str(EXAM / "runtime")]
from adapter import Adapter

TASK = EXAM / "tasks/firewater/firewater-spring-crossing-i01-standard"


def open_level(config, assets, start_ms):
    # Loader completion varies by machine. Vary only the pre-input wait in
    # this test. Phaser still advances the wind and physics on every frame.
    run_for = Clock.run_for
    elapsed = 0

    def advance(clock, milliseconds):
        nonlocal elapsed
        if milliseconds == 4000:  # Adapter.load's final animation wait
            milliseconds = start_ms - elapsed
            if milliseconds <= 0:
                raise RuntimeError("Level loading exceeded the requested start time")
        elapsed += milliseconds
        return run_for(clock, milliseconds)

    with patch.object(Clock, "run_for", advance):
        return Adapter(config, assets)


def check(assets, start_ms):
    config = json.loads((TASK / "tests/instance.json").read_text())
    sections = json.loads((TASK / "solution/route.json").read_text())
    actions = (move for part in sections for count, move in part["moves"] for _ in range(count))
    with closing(open_level(config, assets, start_ms)) as game:
        if game.fingerprint() != config["initial_state_sha256"]:
            raise AssertionError("The opening state changed")
        clock = game.page.evaluate("Phaser.GAMES[0].time.now")
        # The simulated clock and animation callbacks can differ by one frame.
        if abs(clock - start_ms) > 16:
            raise AssertionError(f"Unexpected opening clock {clock} for {start_ms} ms")
        for action in actions:
            if game.step(action).terminated:
                break
        if not game.success() or game.steps > config["max_steps"]:
            raise AssertionError(f"Start {clock} ms, step {game.steps}, {game.metrics()}")
        print(f"Start {clock} ms, step {game.steps}, level_completed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Directory containing game/index.html")
    args = parser.parse_args()
    for start in (6000, 6500):
        check(args.assets, start)
