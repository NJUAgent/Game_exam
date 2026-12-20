"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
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
TASKS = EXAM / "tasks/halite"
sys.path[:0] = [str(EXAM / "benchmarks/halite"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import credit, standings, validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "halite-league-i01-standard"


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

    def test_partial_credit(self):
        self.assertEqual(credit(5000, 20000, [5000, 1]), 0.2)
        self.assertEqual(credit(5000, 20000, [5000, 5000]), 0)
        self.assertEqual(credit(12500, 20000, [12500, 1, 0, 12500]), 0.4)
        self.assertEqual(credit(20000, 20000, [20000, 22000]), 0.8)
        self.assertEqual(credit(22000, 20000, [22000, 20000]), 1)
        self.assertEqual(credit(4000, 20000, [-2, 3000]), 0)
        banks = [12500, 5000]
        scores = [credit(v, instance_schema.TARGETS[i], [v, 25000]) for i, v in enumerate(banks)]
        matches = [{"seed": 101, "tier": i + 3, "won": False, "target": instance_schema.TARGETS[i], "tick": 120,
                    "banks": [bank, 25000], "rewards": [bank, 25000], "status": ["DONE", "DONE"],
                    "net": bank - 5000, "score": scores[i]} for i, bank in enumerate(banks)]
        metrics = {"win": 0, "tiers": standings(matches), "matches": matches, "current_tick": 8, "league_score": sum(scores) / 12}
        final = {"terminated": False, "truncated": False, "success": False, "steps": 248,
                 "metrics": metrics, "return": sum(scores) / 12}
        validate_metrics(final, load(CONTROL))
        self.assertEqual(metrics["tiers"][0]["score"], scores[0] / 4)
        self.assertEqual(metrics["tiers"][2]["score"], 0)
        with patch.dict(metrics["tiers"][1], wins=1), self.assertRaises(ValueError):
            validate_metrics(final, load(CONTROL))
        for key, bad in [("tier", 4), ("won", True), ("target", 12345), ("seed", 100), ("score", 1.0), ("net", 12500),
                         ("banks", [25000, 12500]), ("tick", 119), ("rewards", [12500, 300])]:
            with self.subTest(field=key), patch.dict(matches[0], {key: bad}), self.assertRaises(ValueError):
                validate_metrics(final, load(CONTROL))

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 1)
        cases.append((CONTROL, EXAM / "tests/benchmarks/halite/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                for level, row in enumerate(final["metrics"]["tiers"], start=3):
                    self.assertEqual(row, {"tier": level, "played": 4, "wins": 4 * expected, "score": expected})
                if expected == 0:
                    for m in final["metrics"]["matches"]:
                        self.assertEqual(m["banks"][0], 5000)
                        self.assertGreater(max(m["banks"][1:]), 5000)
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
