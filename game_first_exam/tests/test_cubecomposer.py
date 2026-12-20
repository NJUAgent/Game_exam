"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import shutil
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
TASKS = EXAM / "tasks/cubecomposer"
sys.path[:0] = [str(EXAM / "benchmarks/cubecomposer"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "cubecomposer-primer-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def open_task(task, output, **kwargs):
    # Stage the native code next to the exact level file used by the task image.
    levels = task / "environment/sim/levels.json"
    native = Adapter
    if levels.is_file():
        sim = output / "sim"
        sim.mkdir()
        for name in ("adapter.py", "actions.json", "engine.cjs", "list.cjs", "upstream.cjs"):
            shutil.copyfile(EXAM / "benchmarks/cubecomposer" / name, sim / name)
        shutil.copyfile(levels, sim / "levels.json")
        native = runpy.run_path(str(sim / "adapter.py"))["Adapter"]
    return Game.open(native, load(task), None, output, **kwargs)


def play(task, script, output):
    game = open_task(task, output)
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

    def test_multi_wall_tasks(self):
        for family, menu, counts in [("triple", 14, [2, 2, 3, 3]), ("precision", 16, [3, 3, 3, 3])]:
            sim = TASKS / f"cubecomposer-{family}-i01-standard" / "environment/sim"
            self.assertIn("COPY levels.json /srv/levels.json", (sim / "Dockerfile").read_text().splitlines())
            data = json.loads((sim / "levels.json").read_text())
            self.assertEqual(list(data), [family])
            self.assertEqual([len(level["initial"]) for level in data[family]], counts)
            for level in data[family]:
                self.assertEqual(len(level["target"]), len(level["initial"]))
                self.assertEqual(len(set(level["actions"])), menu)

    def test_expired_session_cannot_win(self):
        task = sorted(TASKS.glob("*-standard"))[-1]
        with tempfile.TemporaryDirectory() as directory:
            config = load(task)
            game = open_task(task, Path(directory), wall_clock=1)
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

    def test_progress_survives_time_limit_and_is_verified(self):
        config = load(CONTROL)
        route = json.loads((CONTROL / "solution/route.json").read_text())
        with tempfile.TemporaryDirectory() as output:
            game = Game.open(Adapter, config, None, Path(output), wall_clock=60)
            try:
                for i, action in enumerate(route[:2]):
                    game.submit({"action": action, "expected_step": i, "request_id": str(i)})
                game.started -= 61
                self.assertTrue(game.observe()["done"])
                self.assertEqual(game.final["reason"], "time_limit")
                verdict = grade(game.final, config, validate_metrics)
                self.assertEqual(verdict["primary_score"], 0.25)
                self.assertFalse(verdict["success"])
                game.final["metrics"]["solution_score"] = 1
                with self.assertRaises(ValueError):
                    grade(game.final, config, validate_metrics)
            finally:
                game.close()

    def test_long_and_undone_programs(self):
        config = load(CONTROL)
        route = json.loads((CONTROL / "solution/route.json").read_text())
        for edit, expected in (("mapReverse", 0.9625), ("undo", 1.0)):
            with self.subTest(edit=edit), tempfile.TemporaryDirectory() as output:
                game = Game.open(Adapter, config, None, Path(output))
                try:
                    for i, action in enumerate(["mapReverse", edit] + route):
                        game.submit({"action": action, "expected_step": i, "request_id": str(i)})
                    verdict = grade(game.final, config, validate_metrics)
                    self.assertTrue(verdict["success"])
                    self.assertAlmostEqual(verdict["primary_score"], expected)
                    game.final["metrics"]["checkpoints"][0][-1] = 1
                    with self.assertRaises(ValueError):
                        grade(game.final, config, validate_metrics)
                finally:
                    game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 8)
        cases.append((CONTROL, EXAM / "tests/benchmarks/cubecomposer/loss.py", 0))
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
