"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
from functools import partial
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
TASKS = EXAM / "tasks/mota"
sys.path[:0] = [str(EXAM / "benchmarks/mota"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "mota-finale-i01-standard"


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

    def test_only_menu_input_resumes_native_actions(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        initial = game.observe()
        self.assertEqual(initial["floor"], "MT1")
        self.assertNotIn("flags", initial["hero"])
        for invalid in ("fly:MT50", "move:0:0", "choices:0", "item:bigKey"):
            game.step(invalid)
            self.assertFalse(game.observe()["accepted"])
            self.assertEqual(initial["hero"], game.observe()["hero"])
            self.assertEqual(initial["grid"], game.observe()["grid"])
        game.step("help")
        menu = game.observe()["menu"]
        self.assertTrue(menu["choices"][4]["available"])
        for invalid in ("up", "choices:15", "choices:2"):
            game.step(invalid)
            self.assertFalse(game.observe()["accepted"])
            self.assertEqual(game.observe()["menu"], menu)
        game.step("choices:6")
        self.assertIsNone(game.observe()["menu"])
        with self.assertRaises(ValueError):
            game.step("turn\nup")

    def test_invalid_flight_after_transport_unlock(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        route = json.loads((CONTROL / "solution/route.json").read_text())
        for cmd in route:
            if cmd.startswith("fly:"):
                break
            game.step(cmd)
        before = game.observe()
        self.assertIn("fly", before["hero"]["items"])
        self.assertNotIn("MT50", before["visited"])
        for destination in ("MT50", "MT49", "MT24", "MT44", "MT0"):
            game.step("fly:" + destination)
            state = game.observe()
            self.assertFalse(state["accepted"])
            self.assertEqual(state["hero"], before["hero"])
            self.assertEqual(state["floor"], before["floor"])
            self.assertEqual(state["visited"], before["visited"])
        self.assertEqual(game.observe()["tick"], before["tick"] + 5)
        game.step(cmd)
        self.assertTrue(game.observe()["accepted"])
        self.assertEqual(game.observe()["floor"], cmd[4:])

    def test_true_end_requires_native_win(self):
        from metric_rules import outcome, TRUE_END
        state = dict(family="finale", floor="MT50", hp=1, atk=380, **{"def": 600}, ending=None)
        self.assertEqual(outcome(state), "PLAY")
        self.assertEqual(outcome(dict(state, ending="纯净版-NE（生命）")), "LOSS")
        self.assertEqual(outcome(dict(state, ending=TRUE_END, floor="MT49")), "LOSS")
        self.assertEqual(outcome(dict(state, ending=TRUE_END, hp=0)), "LOSS")
        self.assertEqual(outcome(dict(state, ending=TRUE_END)), "WIN")

    def test_preserve_progress(self):
        from metric_rules import score, TRUE_END
        m = dict(highest=25, floor="MT1", hp=1, atk=30, **{"def": 60}, ending=None)
        self.assertAlmostEqual(score(m), 0.8 * 24 / 49)
        with self.assertRaises(ValueError):
            score(dict(m, floor="MT26"))
        top = dict(m, highest=50, floor="MT50")
        self.assertEqual(score(top), 0.8)
        self.assertEqual(score(dict(top, ending=TRUE_END)), 1.0)
        self.assertEqual(score(dict(top, hp=0, ending=TRUE_END)), 0.8)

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
                verify = partial(validate_metrics, episode_path=Path(directory) / "episode.jsonl")
                verdict = grade(game.final, config, verify)
                self.assertTrue(verdict["result_valid"])
                self.assertEqual(verdict["primary_score"], 0)
            finally:
                game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 1)
        cases.append((CONTROL, EXAM / "tests/benchmarks/mota/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                episode = output / "episode.jsonl"
                verify = partial(validate_metrics, episode_path=episode)
                result = grade(final, load(task), verify)
                if expected == 1:
                    self.assertEqual(final["steps"], 1499)
                    self.assertEqual(final["metrics"]["hp"], 41477)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                for field in ("win", "score"):
                    altered = {**final, "metrics": {**final["metrics"], field: 1 - expected}}
                    with self.assertRaises(ValueError):
                        grade(altered, load(task), verify)
                rows = [json.loads(line) for line in episode.read_text().splitlines()]
                for field, value in (("action", "up"), ("state_sha256", "0" * 64)):
                    original = rows[1][field]
                    rows[1][field] = value if value != original else "turn"
                    episode.write_text("".join(json.dumps(row) + "\n" for row in rows))
                    with self.assertRaisesRegex(ValueError, "trajectory"):
                        grade(final, load(task), verify)
                    rows[1][field] = original
                episode.unlink()
                with self.assertRaises(FileNotFoundError):
                    grade(final, load(task), verify)


if __name__ == "__main__":
    unittest.main()
