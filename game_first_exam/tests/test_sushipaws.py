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
TASKS = EXAM / "tasks/sushipaws"
sys.path[:0] = [str(EXAM / "benchmarks/sushipaws"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "sushipaws-snack-i01-standard"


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

    def test_inputs_and_delayed_bite(self):
        task = TASKS / "sushipaws-perfect-i01-standard"
        game = Adapter(load(task))
        self.addCleanup(game.close)
        start = game.fingerprint()
        obs = game.observe()
        self.assertEqual([cat["name"] for cat in obs["cats"]], ["Miso", "Nori", "Mochi", "Pippa"])
        self.assertEqual(len(obs["plates"]), 16)
        obs["cats"][0]["score"] = 9999
        obs["plates"][0].clear()
        obs["target"].clear()
        self.assertTrue(game.observe()["target"])
        self.assertEqual(game.observe()["cats"][0]["score"], 0)
        self.assertEqual(len(game.observe()["plates"][0]), 4)
        for action in ("restart", "d-1", "d16", "d0+eat+dash", "d3+eat+eat", "wait+boost"):
            with self.assertRaises(ValueError):
                game.step(action)
        self.assertEqual(game.fingerprint(), start)
        self.assertFalse(game.step("d4+dash+eat").terminated)
        self.assertEqual(game.state["ticks"], 15)
        self.assertGreater(game.state["cats"][0]["z"], 3.25)
        self.assertGreater(game.state["cooldown"], 0)
        self.assertGreater(game.state["cats"][0]["busy"], 0)
        self.assertEqual(game.state["score"], 0)
        self.assertEqual(game.metrics()["bites"], [])
        for action in ("wait", "d0", "d15"):
            self.assertFalse(game.step(action).terminated)
        self.assertEqual(game.state["bite"], [53, "Ikura", 180, 1])
        self.assertEqual(game.metrics()["bites"], [[53, "Ikura", 180, 1]])

    def test_partial_score_and_ranking(self):
        from metric_rules import score
        config = load(TASKS / "sushipaws-perfect-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        total = sum(game.step(action).reward for action in ("d4+dash+eat", "wait", "d0", "d15"))
        m = game.metrics()
        self.assertAlmostEqual(total, m["round_score"])
        self.assertTrue(0 < total < 0.5)
        final = {"metrics": m, "steps": 4, "success": False, "terminated": False,
                 "return": total, "truncated": False}
        validate_metrics(final, config)
        with patch.dict(m, {"round_score": 1}), self.assertRaises(ValueError):
            validate_metrics(final, config)
        m.update(ticks=4501, done=True, score=25, rank=2)
        self.assertAlmostEqual(score(m, [25, 30, 25, 20]), 0.45)

    def test_idle_round_closes_on_the_last_tick(self):
        config = load(TASKS / "sushipaws-perfect-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        for _ in range(300):
            self.assertFalse(game.step("wait").terminated)
        self.assertFalse(game.state["done"])
        self.assertEqual(game.state["ticks"], 4500)
        self.assertTrue(game.step("wait").terminated)
        self.assertFalse(game.success())
        m = game.metrics()
        self.assertTrue(m["done"])
        self.assertEqual(m["ticks"], 4501)
        self.assertEqual(m["rank"], 4)
        self.assertEqual(m["score"], 500)
        self.assertEqual(m["eaten"], 0)
        self.assertEqual(m["bites"], [])
        validate_metrics({"metrics": m, "steps": 301, "success": False, "terminated": True,
                          "return": 0, "truncated": False}, config)
        with self.assertRaises(ValueError):
            game.step("wait")

    def test_perfect_round_and_bite_evidence(self):
        task = TASKS / "sushipaws-perfect-i01-standard"
        config = load(task)
        route = json.loads((task / "solution/route.json").read_text())
        self.assertEqual(len(route), 301)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in route[:-1]:
            self.assertFalse(game.step(action).terminated)
        self.assertTrue(game.step(route[-1]).terminated)
        self.assertTrue(game.success())
        m = game.metrics()
        self.assertEqual(m["scores"][0], m["score"])
        self.assertEqual(m["rank"], 1)
        self.assertEqual(m["wasabiHits"], 0)
        self.assertTrue(m["bites"])
        final = {"metrics": m, "steps": len(route), "success": True, "terminated": True,
                 "return": 1, "truncated": False}
        validate_metrics(final, config)
        for key, value in (("win", 0), ("ticks", 4500), ("done", False), ("rank", 4),
                           ("score", 0), ("eaten", 0), ("best", 0), ("golden", -1),
                           ("wasabiHits", 1), ("scores", []), ("bites", [])):
            with patch.dict(m, {key: value}), self.assertRaises(ValueError):
                validate_metrics(final, config)
        m["bites"][0][0] = m["ticks"] + 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config)
        self.assertLessEqual(game.metrics()["bites"][0][0], m["ticks"])
        m["scores"].clear()
        self.assertEqual(len(game.metrics()["scores"]), 4)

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
        self.assertEqual(len(cases), 5)
        cases.append((CONTROL, EXAM / "tests/benchmarks/sushipaws/loss.py", 0))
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
