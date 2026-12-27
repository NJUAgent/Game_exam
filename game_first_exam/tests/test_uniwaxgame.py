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

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/uniwaxgame"
sys.path[:0] = [str(EXAM / "benchmarks/uniwaxgame"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "uniwaxgame-islet-i01-standard"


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

    def test_island_start(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.observe()["offered"].clear()
        self.assertEqual(len(game.observe()["offered"]), 3)
        with self.assertRaises(ValueError):
            game.step("skip")
        self.assertEqual(game.metrics()["decisions"], 0)

    @staticmethod
    def run_page(game, config, actions):
        request = {"level": game.level, "seed": config["seed"], "actions": actions}
        replay = subprocess.run(
            ["node", str(EXAM / "tests/benchmarks/uniwaxgame/native.cjs"), str(game.page)],
            input=json.dumps(request), text=True, capture_output=True, timeout=15, check=True,
        )
        return json.loads(replay.stdout)

    def check_native(self, task, actions):
        """Play the same commands as mouse clicks and key presses in the original page."""
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        reference = self.run_page(game, config, actions)
        starters = {4: 1, 5: 5, 6: 6, 8: 13, 9: 12, 10: 14, 11: 12, 12: 2}
        if actions and actions[0].startswith("pick"):
            card = game.state["offered"][int(actions[0][-1]) - 1]["id"]
            self.assertEqual(reference["states"][1]["items"], [starters[game.level], card])
        self.assertEqual(len(reference["states"]), len(actions) + 1)
        self.assertEqual(game.state, reference["states"][0])
        for step, (action, expected) in enumerate(zip(actions, reference["states"][1:]), 1):
            transition = game.step(action)
            self.assertEqual(game.state, expected, f"{task.name} decision {step}: {action}")
            self.assertEqual(transition.reward, int(expected["won"]))
            self.assertEqual(transition.terminated, expected["won"] or expected["lost"])
            self.assertFalse(transition.truncated)
            self.assertEqual(game.metrics()["decisions"], step)
        if game.success() and game.level < 12:
            carry = reference["carry"]
            self.assertEqual(carry["next"], game.level + 1)
            self.assertIn(carry["card"], carry["items"])
            self.assertEqual(carry["balance"], max(0, carry["hearts"] - 1))
        return game

    def test_three_native_offers_and_fog(self):
        for task in sorted(TASKS.glob("*-standard")):
            for n in range(1, 4):
                with self.subTest(task=task.name, pick=n):
                    game = self.check_native(task, [f"pick{n}", "wait", "undo"])
                    public = game.observe()
                    if game.level >= 10:
                        self.assertTrue(public["fog"])
                        self.assertFalse(set(public["blocked"]) & set(public["fog"]))
                    if game.level == 11:
                        self.assertIsNone(public["shadow"])
                    self.doCleanups()

    def test_undo_restores_spent_item_only_once(self):
        game = self.check_native(CONTROL, ["pick2", "1,0", "undo", "undo"])
        self.assertNotIn("undo", game.state["moves"])
        self.assertEqual(game.steps, 4)
        for task in sorted(TASKS.glob("*-standard")):
            route = json.loads((task / "solution/route.json").read_text())
            i = next(i for i, a in enumerate(route) if a.startswith("i"))
            if i == len(route) - 1:
                continue
            with self.subTest(task=task.name):
                game = self.check_native(task, route[:i + 1] + ["undo"])
                self.assertEqual(len(game.state["items"]), 2)
                self.assertNotIn("undo", game.state["moves"])
                self.doCleanups()

    def test_invalid_destination_does_not_advance_shadow(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.step("pick1")
        before = game.observe()
        game.step("9,9")
        self.assertEqual(game.observe(), before)
        self.assertEqual(game.steps, 2)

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
        self.assertEqual(len(cases), 8)
        cases.append((CONTROL, EXAM / "tests/benchmarks/uniwaxgame/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                events = [json.loads(line) for line in (output / "episode.jsonl").read_text().splitlines()]
                self.assertEqual(events[-1], {"event": "final", **final})
                self.assertEqual(len(events), final["steps"] + 2)
                replay = self.check_native(task, [event["action"] for event in events[1:-1]])
                self.assertEqual(final["metrics"], replay.metrics())
                self.assertEqual(final["return"], sum(event["reward"] for event in events[1:-1]))
                frames, _ = imageio_ffmpeg.count_frames_and_secs(str(output / "replay.mp4"))
                self.assertEqual(frames, final["steps"] + 1)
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
