"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import random
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/hungrygeese"
sys.path[:0] = [str(EXAM / "benchmarks/hungrygeese"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from bots import ADJ, Controller, timed_paths
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "hungrygeese-league-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def play(task, script, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = GameClient(f"http://127.0.0.1:{server.server_port}", startup_timeout=3)
            with patch("game_client.GameClient", return_value=client):
                runpy.run_path(str(script), run_name="__main__")
        finally:
            server.shutdown()
            worker.join()
            game.close()
    return json.loads((output / "final.json").read_text())


class NativeTests(unittest.TestCase):
    def test_opening(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        game.spec()
        game.observe()
        self.assertEqual(game.frame().shape[2], 3)
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        config["seed"] += 1
        with self.assertRaises(ValueError):
            validate_instance(config)

    def test_public_opponents(self):
        # The food to the east is contested and the only safe exit is west.
        obs = {"step": 7, "geese": [[12, 23], [2, 3], [24], [44]], "food": [13, 52]}
        before = json.dumps(obs)
        state = random.getstate()
        for tier in sorted(set().union(*instance_schema.LINEUPS.values())):
            with self.subTest(tier=tier):
                bot = Controller(tier, {})
                self.assertEqual(bot(obs, 0), "WEST")
                self.assertEqual(bot.previous, {0: 12, 1: 2, 2: 24, 3: 44})
                self.assertEqual(json.dumps(obs), before)
                self.assertEqual(random.getstate(), state)

    def test_tail_release_forecast(self):
        self.assertEqual(ADJ[0], (66, 1, 11, 10))
        self.assertEqual(timed_paths([0], {0: 2}), {})
        self.assertEqual(timed_paths([0], {1: 2})[1], 2)
        self.assertGreater(timed_paths([0], {1: 3})[1], 2)

    def test_partial_credit(self):
        # An outright first place counts. Ties and early exits never do.
        matches = [{"seed": 201 + i, "tier": "basic", "tick": 30, "scores": scores,
                    "opponents": list(instance_schema.LINEUPS["basic"]),
                    "status": ["DONE"] + [status] * 3, "length": 2, "won": i == 0}
                   for i, (scores, status) in enumerate((
                       ([3102, 3004, 2501, 2001], "DONE"),
                       ([3002, 3002, 2501, 2001], "DONE"),
                       ([3002, 3101, 3101, 3101], "ACTIVE")))]
        metrics = {"win": 0, "wins": 1, "matches": matches, "current_tick": 8, "win_rate": 0.05}
        final = {"terminated": False, "truncated": False, "success": False, "steps": 98,
                 "metrics": metrics, "return": 0.05}
        validate_metrics(final, load(CONTROL))
        for key, bad in [("tier", "greedy"), ("seed", 200), ("won", False), ("opponents", []),
                         ("scores", [3102, 3102, 2501, 2001]), ("tick", 29)]:
            with self.subTest(field=key), patch.dict(matches[0], {key: bad}), self.assertRaises(ValueError):
                validate_metrics(final, load(CONTROL))

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 1)
        cases.append((CONTROL, EXAM / "tests/benchmarks/hungrygeese/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
