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
TASKS = EXAM / "tasks/fillets"
sys.path[:0] = [str(EXAM / "benchmarks/fillets"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "fillets-harbor-i01-standard"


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

    def test_native_checkpoints_and_branch(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        self.assertEqual(game.spec()["action_schema"]["enum"][-2:], ["undo", "redo"])
        opening = game.observe()
        for action in ("undo", "redo"):
            game.step(action)
            self.assertEqual(game.observe(), opening)
        for _ in range(6):
            game.step("R")
        escaped = game.observe()
        self.assertEqual(game.score(), 0.5)
        # prog_save.lua coalesces ordinary swimming. A single undo here
        # restores the opening, including the fish's original direction.
        self.assertEqual(game.step("undo").reward, -0.5)
        self.assertEqual(game.observe(), dict(opening, moved=1))
        self.assertEqual(game.step("redo").reward, 0.5)
        self.assertEqual(game.observe(), escaped)
        game.step("undo")
        game.step("d")
        branch = game.observe()
        game.step("redo")
        self.assertEqual(game.observe(), dict(branch, moved=0))
        self.assertEqual(game.tick, 13)
        self.assertEqual(game.score(), 0)

    def test_recorded_undo_and_redo(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            final = play(CONTROL, EXAM / "tests/benchmarks/fillets/history.py", output)
            events = [json.loads(line) for line in (output / "episode.jsonl").read_text().splitlines()]
            steps = [event for event in events if event["event"] == "step"]
            self.assertEqual(len(steps), 20)
            self.assertEqual([(e["action"], e["reward"]) for e in steps[5:8]],
                             [("R", 0.5), ("undo", -0.5), ("redo", 0.5)])
            self.assertEqual(grade(final, load(CONTROL), validate_metrics)["primary_score"], 1)
            self.assertGreater((output / "replay.mp4").stat().st_size, 0)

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
        self.assertEqual(len(cases), 6)
        cases.append((CONTROL, EXAM / "tests/benchmarks/fillets/loss.py", 0))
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
