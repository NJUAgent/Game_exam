"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import subprocess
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
TASKS = EXAM / "tasks/robotcoder"
sys.path[:0] = [str(EXAM / "benchmarks/robotcoder"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "robotcoder-parcel-i01-standard"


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

    def test_map_coverage(self):
        from metric_rules import LEVELS, OPENING, RETURN, TARGETS

        self.assertEqual(len(LEVELS), 17)
        self.assertEqual({seq[0] for seq in LEVELS.values()}, set(OPENING))
        self.assertEqual({n for seq in LEVELS.values() for n in seq[1:]}, set(RETURN))
        self.assertEqual(set(OPENING) | set(RETURN), set(range(3, 24)))
        self.assertEqual(set(TARGETS), set(range(3, 24)))
        self.assertEqual({f for f, seq in LEVELS.items() if len(seq) == 1},
                         {"parcel", "pair", "stairs"})
        for seq in LEVELS.values():
            self.assertLessEqual(len(seq), 3)
            self.assertEqual(len(seq), len(set(seq)))

    def test_dock_position_and_direction(self):
        task = TASKS / "robotcoder-rows-i01-standard"
        route = json.loads((task / "solution/route.json").read_text())
        for wrong in (route[:-2], route[:-1] + ["right"]):
            game = Adapter(load(task))
            self.addCleanup(game.close)
            self.assertIsNone(game.observe()["dock"])
            for action in wrong:
                self.assertFalse(game.step(action).terminated)
            dock = game.observe()["dock"]
            self.assertIsNotNone(dock)
            self.assertEqual(game.observe()["robot"], dock)
            self.assertTrue(game.step("run").terminated)
            last = game.metrics()["runs"][-1]
            self.assertFalse(last["crashed"])
            self.assertEqual("".join(last["grid"]).count("G"), 3)
            if wrong[-1] == "right":
                self.assertEqual(last["robot"][:2], dock[:2])
                self.assertNotEqual(last["robot"][2], dock[2])
            else:
                self.assertNotEqual(last["robot"][:2], dock[:2])
            self.assertEqual(game.metrics()["cleared"], 1)
            self.assertFalse(game.success())

    def test_queue_and_crash(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        start = game.observe()
        game.step("drop")
        self.assertEqual(start["robot"], game.observe()["robot"])
        self.assertTrue(game.step("run").terminated)
        self.assertTrue(game.metrics()["runs"][0]["crashed"])
        self.assertFalse(game.success())
        with self.assertRaises(ValueError):
            game.step("left")

    def test_interpreter_and_caps(self):
        from metric_rules import ticks

        self.assertEqual(ticks("2<3_))"), 24)
        solution = json.loads((CONTROL / "solution/route.json").read_text())[:-1]
        cases = [
            (["end"], 0, True),
            (["repeat2", "go"], 0, True),
            (["repeat9"] * 4 + ["left"] + ["end"] * 4, 1024, True),
            (solution + ["left"] * 5, 15, False),
            (solution + ["repeat2", "end"], 14, False),
        ]
        for actions, cost, crashed in cases:
            with self.subTest(actions=actions):
                game = Adapter(load(CONTROL))
                self.addCleanup(game.close)
                for action in actions:
                    game.step(action)
                self.assertTrue(game.step("run").terminated)
                run = game.metrics()["runs"][0]
                self.assertEqual(run["executed"], cost)
                self.assertEqual(run["crashed"], crashed)
                if not crashed:
                    self.assertIn("G", "".join(run["grid"]))
                self.assertFalse(game.success())

    def test_consecutive_maps(self):
        task = TASKS / "robotcoder-corridor-i01-standard"
        route = json.loads((task / "solution/route.json").read_text())
        first = route[:route.index("run")]
        for extra in ([], ["left"]):
            game = Adapter(load(task))
            self.addCleanup(game.close)
            for action in first + extra:
                game.step(action)
            result = game.step("run")
            self.assertEqual(result.reward, 0)
            self.assertEqual(result.terminated, bool(extra))
            self.assertFalse(game.success())
            if not extra:
                self.assertEqual(game.observe()["level"], 14)
                self.assertEqual(game.observe()["program"], "")
                self.assertTrue(game.step("run").terminated)
                self.assertFalse(game.success())
                self.assertEqual(game.metrics()["cleared"], 1)

    def test_expired_session_cannot_win(self):
        task = sorted(TASKS.glob("*-standard"))[-1]
        with tempfile.TemporaryDirectory() as directory:
            config = load(task)
            game = Game.open(Adapter, config, None, Path(directory), wall_clock=1)
            try:
                game.observe()
                game.started -= 2
                self.assertTrue(game.observe()["done"])
                self.assertEqual(game.final["reason"], "time_limit")
                verdict = grade(game.final, config, validate_metrics)
                self.assertTrue(verdict["result_valid"])
                self.assertEqual(verdict["primary_score"], 0)
            finally:
                game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 17)
        cases.append((CONTROL, EXAM / "tests/benchmarks/robotcoder/loss.py", 0))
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
