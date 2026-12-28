"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

from contextlib import closing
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

from imageio_ffmpeg import count_frames_and_secs

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/fluidpush"
sys.path[:0] = [str(EXAM / "benchmarks/fluidpush"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "fluidpush-glade-i01-standard"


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
        tasks = sorted(TASKS.glob("*-standard"))
        self.assertEqual(len(tasks), 12)
        for task in tasks:
            config = load(task)
            for run in (1, 2):
                with self.subTest(task=task.name, run=run), closing(Adapter(config)) as game:
                    game.spec()
                    game.observe()
                    self.assertEqual(game.frame().shape[2], 3)
                    self.assertEqual(game.fingerprint(), config["initial_state_sha256"])

    def test_seed_is_frozen(self):
        config = load(CONTROL)
        config["seed"] += 1
        with self.assertRaises(ValueError):
            validate_instance(config)

    def test_drag(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.observe()["pixels"].clear()
        self.assertGreater(len(game.observe()["pixels"]), 0)
        game.step("wait")
        self.assertFalse(game.success())

    def test_native_goal(self):
        from metric_rules import LEVELS, at_goal
        self.assertEqual(sorted(LEVELS.values()), list(range(1, 13)))
        self.assertTrue(at_goal([[26, 18]], [19.2, 19.2]))
        self.assertFalse(at_goal([[28, 18]], [19.2, 19.2]))
        self.assertFalse(at_goal([], [19.2, 19.2]))

    def test_actions_and_walls(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        self.assertEqual(len(game.observe()["terrain"]), 64)
        self.assertIn("#", "".join(game.observe()["terrain"]))
        self.assertIn("red", game.observe()["objects"])
        for move in ("1,2", "0,0,100,0", "356,0,1,1", "-100,0,2,2"):
            with self.assertRaises(ValueError):
                game.step(move)
        game.step("0,0,1,1")
        self.assertFalse(game.success())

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

    def check_recording(self, output, final):
        events = [json.loads(line) for line in (output / "episode.jsonl").read_text().splitlines()]
        moves = [entry for entry in events if entry["event"] == "step"]
        self.assertEqual(events[-1], {"event": "final", **final})
        self.assertEqual([entry["step"] for entry in moves], list(range(1, final["steps"] + 1)))
        self.assertEqual(sum(entry["reward"] for entry in moves), final["return"])
        self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
        frames, _ = count_frames_and_secs(str(output / "replay.mp4"))
        self.assertEqual(frames, len(moves) + 1)  # Opening, then one frame per accepted action.

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 12)
        cases.append((CONTROL, EXAM / "tests/benchmarks/fluidpush/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.check_recording(output, final)
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
