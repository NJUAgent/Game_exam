"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import hashlib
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
TASKS = EXAM / "tasks/escapethepit"
sys.path[:0] = [str(EXAM / "benchmarks/escapethepit"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler, InvalidAction

register_instance_schema(instance_schema)
CONTROL = TASKS / "escapethepit-escape-i01-standard"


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

    def test_only_arrows_reach_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Game.open(Adapter, load(CONTROL), None, Path(directory))
            try:
                before = game.adapter.fingerprint()
                for action in ("]", "9", "ArrowRight", "right\nright", "nextLevel", "wait"):
                    with self.assertRaises(InvalidAction):
                        game.submit({"action": action, "expected_step": 0, "request_id": action})
                    with self.assertRaises(ValueError):
                        game.adapter.step(action)
                self.assertEqual(game.observe()["step"], 0)
                self.assertEqual(game.adapter.fingerprint(), before)
            finally:
                game.close()

    def test_native_campaign_trace(self):
        # Fixture recorded via numerical keydown and transitionend events in
        # upstream 61bcf92, including the original board.js and browser handlers.
        task = TASKS / "escapethepit-escape-i01-standard"
        game = Adapter(load(task))
        self.addCleanup(game.close)
        fields = ("depth", "player", "red", "blue", "escaped")
        frames = [game.observe()]
        for move in json.loads((task / "solution/route.json").read_text()):
            game.step(move)
            frames.append(game.observe())
        trace = [{k: frame[k] for k in fields} for frame in frames]
        encoded = json.dumps(trace, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "5aeb2ef5c9ce4386a205dbd8813247da8f094644caa565bdc629654f762f17f9")

    def test_native_capture_and_recovery(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        for _ in range(8):
            self.assertFalse(game.step("right").terminated)
        self.assertEqual(game.observe()["red"], [[2, 1], [3, 1], [4, 1], [5, 1]])
        game.step("up")
        game.step("up")
        self.assertEqual(game.observe()["red"], [[0, 1], [1, 1], [2, 1], [3, 1]])
        self.assertFalse(game.step("up").terminated)
        self.assertEqual(game.observe()["player"], [0, 4])
        self.assertEqual(game.metrics()["changes"], [[8, "exit", 8], [11, "caught", 9]])
        for _ in range(16):
            transition = game.step("right")
        self.assertFalse(transition.terminated)
        self.assertAlmostEqual(transition.reward, 1 / 9)
        self.assertFalse(game.observe()["escaped"])
        self.assertEqual(game.metrics()["changes"][-1], [27, "exit", 7])
        self.assertAlmostEqual(game.metrics()["score"], 2 / 9)

    def test_native_boundary_turn_and_two_snakes(self):
        # Native depth 6 traces from the upstream scripts, revision 61bcf92.
        task = TASKS / "escapethepit-escape-i01-standard"
        for delay in (False, True):
            game = Adapter(load(task))
            self.addCleanup(game.close)
            for _ in range(24):
                game.step("right")
            self.assertEqual(game.observe()["depth"], 6)
            if delay:
                game.step("left")
                state = game.observe()
                self.assertEqual(state["player"], [0, 4])
                self.assertEqual(state["red"], [[1, 1], [2, 1], [2, 0], [1, 0]])
                self.assertEqual(state["blue"], [[6, 3], [7, 3], [7, 4], [7, 5], [8, 5]])
            for _ in range(8 if delay else 4):
                game.step("right")
            self.assertFalse(game.success())
            self.assertAlmostEqual(game.metrics()["score"], (3 + int(delay)) / 9)
            self.assertEqual(game.metrics()["changes"][-1],
                             [33, "exit", 5] if delay else [28, "caught", 7])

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
        self.assertEqual(len(cases), 1)
        cases.append((CONTROL, EXAM / "tests/benchmarks/escapethepit/loss.py", 0))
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
                m = final["metrics"]
                if expected:
                    self.assertEqual(final["steps"], 87)
                    self.assertTrue(final["budget_exhausted"])
                    self.assertTrue(m["escaped"])
                    self.assertEqual(final["reason"], "native_terminated")
                if not expected:
                    self.assertEqual(final["reason"], "step_limit")
                    self.assertEqual(m["changes"], [])
                original = m["changes"]
                m["changes"] = [[8, "exit", 7]]
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)
                m["changes"] = original
                m["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
