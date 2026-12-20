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
TASKS = EXAM / "tasks/skyisles"
sys.path[:0] = [str(EXAM / "benchmarks/skyisles"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "skyisles-meadow-i01-standard"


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

    def test_native_physics_and_mural(self):
        source = """
          import { Player, Rng, THREE, buildIslands, buildBridges, ChimePuzzle } from './native.mjs'
          const scene = new THREE.Scene()
          const rng = new Rng(20260718)
          const islands = buildIslands(scene, rng)
          const bridges = buildBridges(scene, islands.islands, rng)
          scene.updateMatrixWorld(true)
          const p = new Player(scene, null, [...islands.colliders, ...bridges.colliders])
          p.orbit.yaw = 0
          const tick = (x, press, hold) => p.update(1/60, {x, z: 0, jumpPressed: press, jumpHeld: hold}, 0)
          for (let i = 0; i < 30; i++) tick(0, false, false)
          for (let i = 0; i < 66; i++) {
            tick(-1, i === 0 || i === 24, true)
            if (i % 6 === 5) console.log(JSON.stringify([...p.pos.toArray(), p.move.gliding]))
          }
          const puzzle = new ChimePuzzle()
          if (puzzle.play(2).progress !== 1 || puzzle.play(0).progress !== 0) throw Error('reset')
          for (const note of [2, 4, 0, 3, 1]) puzzle.play(note)
          if (!puzzle.portalOpen) throw Error('portal')
        """
        native = subprocess.check_output(["node", "--input-type=module", "-e", source],
                                         cwd=EXAM / "benchmarks/skyisles", text=True)
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        actions = ["W+jump"] + ["W+hold"] * 3 + ["W+jump"] + ["W+hold"] * 6
        for action, line in zip(actions, native.splitlines(), strict=True):
            game.step(action)
            expected = json.loads(line)
            obs = game.observe()
            for actual, value in zip(obs["position"], expected[:3]):
                self.assertAlmostEqual(actual, value, places=7)
            self.assertEqual(obs["gliding"], expected[3])
        self.assertTrue(game.observe()["gliding"])

    def test_stars_wrong_note_and_sealed_contacts(self):
        task = TASKS / "skyisles-stars-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        initial = game.fingerprint()
        game.observe()["mural"].clear()
        with self.assertRaises(ValueError):
            game.step("teleport")
        self.assertEqual(initial, game.fingerprint())
        for _ in range(6):
            game.step("E")
        self.assertEqual(game.observe()["near"], "moon")
        result = game.step("ring")
        self.assertFalse(result.terminated)
        self.assertEqual(result.reward, 0)
        self.assertEqual(game.observe()["status"], "PLAY")
        metrics = game.metrics()
        final = {"metrics": metrics, "steps": 7, "terminated": False,
                 "success": False, "return": 0, "truncated": False}
        validate_metrics(final, config)
        for field, bad in [("ticks", 30), ("best_progress", 1), ("performance", 1), ("progress", 1), ("crossing", [-5.2, 2.1, 3.4])]:
            with patch.dict(metrics, {field: bad}), self.assertRaises(ValueError):
                validate_metrics(final, config)
        metrics["notes"][0]["position"] = [0, 0, 0]
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

    def test_open_portal_allows_replaying_a_note(self):
        config = load(TASKS / "skyisles-stars-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        route = TASKS / "skyisles-harmony-i01-standard/solution/route.json"
        moves = json.loads(route.read_text())
        for action in moves[:len(moves) - moves[::-1].index("ring")]:
            self.assertFalse(game.step(action).terminated)
        self.assertFalse(game.step("ring").terminated)
        self.assertEqual(game.observe()["ring"], "replay")
        self.assertTrue(game.observe()["open"])
        final = {"metrics": game.metrics(), "steps": game.steps, "terminated": False,
                 "success": False, "return": 0.7, "truncated": False}
        validate_metrics(final, config)
        self.assertEqual(game.observe()["performance"], 0.7)
        with patch.dict(final["metrics"]["visits"][0], {"position": [0, 0, 0]}), self.assertRaises(ValueError):
            validate_metrics(final, config)
        final["metrics"]["notes"][-1]["type"] = "correct"
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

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
        cases.append((CONTROL, EXAM / "tests/benchmarks/skyisles/loss.py", 0))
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
