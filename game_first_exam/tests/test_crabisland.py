"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/crabisland"
sys.path[:0] = [str(EXAM / "benchmarks/crabisland"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "crabisland-grove-i01-standard"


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

    def test_island(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.observe()["trees"].clear()
        self.assertTrue(game.observe()["trees"])
        game.step("space")
        self.assertLess(game.observe()["hp"], 100)

    def test_walk_without_harvesting_or_building(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        before = game.observe()
        game.step("d")
        after = game.observe()
        self.assertGreater(after["x"], before["x"])
        self.assertEqual(after["wood"], before["wood"])
        self.assertEqual(after["blocks"], before["blocks"])
        game.step("wait")
        self.assertLess(game.observe()["hp"], after["hp"])

    def check_page(self, task, actions):
        """Replay every hold as 16 individual keyboard-driven animation frames."""
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        reference = EXAM / "tests/benchmarks/crabisland/native.cjs"
        request = json.dumps({"seed": config["seed"], "actions": actions})
        raw = subprocess.check_output(["node", str(reference), str(game.page)],
                                      text=True, input=request, timeout=120)
        states = json.loads(raw)
        self.assertEqual(len(states), len(actions) + 1)
        self.assertEqual(game.state, states[0])
        for i, (action, expected) in enumerate(zip(actions, states[1:]), 1):
            transition = game.step(action)
            self.assertEqual(game.state, expected, f"{config['family']} decision {i}: {action}")
            self.assertEqual(transition.terminated, expected["hp"] < 0)
            self.assertEqual(transition.policy_stop, game.success())
            self.assertEqual(transition.reward, int(game.success()))
        return game

    def test_pure_movement_matches_page_after_smoke_spawns(self):
        self.check_page(CONTROL, ["d", "d", "d", "d", "d", "d", "d", "wait", "a+w"])

    def test_short_presses_and_key_combinations(self):
        actions = ["d:1", "d:2", "a+w:7", "wait:3", "s+space:15", "space+e:6", "d+space+e:1", "e:16"]
        game = self.check_page(CONTROL, actions)
        for invalid in ("d:0", "d:17", "d:-1", "wait:1.5", "d:2:3"):
            with self.assertRaises(ValueError):
                game.step(invalid)
        self.assertEqual(game.steps, len(actions))

    def test_split_hold_preserves_physics_but_costs_two_decisions(self):
        split = self.check_page(CONTROL, ["d:1", "d:15"])
        continuous = self.check_page(CONTROL, ["d"])
        self.assertEqual(split.state, continuous.state)
        self.assertEqual(split.steps, 2)
        self.assertEqual(continuous.steps, 1)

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
        self.assertEqual(len(cases), 9)
        cases.append((CONTROL, EXAM / "tests/benchmarks/crabisland/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertEqual(final["reason"], "policy_stop" if expected else "step_limit", final.get("error"))
                events = [json.loads(line) for line in (output / "episode.jsonl").read_text().splitlines()]
                self.assertEqual(events[-1], {"event": "final", **final})
                self.assertEqual(len(events), final["steps"] + 2)
                replay = self.check_page(task, [event["action"] for event in events[1:-1]])
                self.assertEqual(replay.metrics(), final["metrics"])
                self.assertEqual(final["return"], sum(event["reward"] for event in events[1:-1]))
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
