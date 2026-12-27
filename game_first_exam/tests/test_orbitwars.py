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
TASKS = EXAM / "tasks/orbitwars"
sys.path[:0] = [str(EXAM / "benchmarks/orbitwars"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import SERIES, validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "orbitwars-duel-i01-standard"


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
    def test_continuous_control(self):
        from metric_rules import Campaign, campaign_complete

        def run(missing_turn=None, weak_turn=None, end=90):
            campaign = Campaign("relay")
            for turn in range(1, end + 1):
                observed = {"hold": list(range(12, 20)), "production": 40, "territory": 20}
                if turn == missing_turn:
                    observed["hold"].remove(12)
                if turn == weak_turn:
                    observed["production"] = 29
                campaign.update(turn, observed, turn == end)
            return campaign_complete("relay", campaign.progress())

        self.assertTrue(run())
        self.assertTrue(run(missing_turn=34))
        self.assertTrue(run(end=61))
        self.assertFalse(run(missing_turn=35))
        self.assertFalse(run(missing_turn=90))
        self.assertFalse(run(weak_turn=45))
        self.assertFalse(run(missing_turn=61, end=61))

    def test_native_series_openings(self):
        from kaggle_environments.core import Environment
        from kaggle_environments.envs.orbit_wars import orbit_wars as native

        for family, rules in SERIES.items():
            task = TASKS / f"orbitwars-{family}-i01-standard"
            config = load(task)
            game = Adapter(config)
            self.addCleanup(game.close)
            self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
            self.assertEqual(config["seed"], rules["seeds"][0])
            self.assertEqual(config["max_steps"], rules["turns"] * len(rules["seeds"]))
            seats = 1 + len(rules["opponents"])
            for seed in rules["seeds"]:
                with self.subTest(family=family, seed=seed):
                    game.open_match(seed, rules["turns"])
                    baseline = Environment(
                        specification=native.specification,
                        configuration={"episodeSteps": rules["turns"] + 1, "seed": seed},
                        interpreter=native.interpreter, renderer=native.renderer,
                        html_renderer=native.html_renderer,
                    )
                    baseline.reset(seats)
                    self.assertEqual(game.env.state, baseline.state)
                    starting = {p[1]: p[5] for p in game.observe()["planets"] if p[1] >= 0}
                    self.assertEqual(starting, dict.fromkeys(range(seats), 10))

    def test_series(self):
        task = TASKS / "orbitwars-frontier-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        for move in json.loads((task / "solution/route.json").read_text()):
            result = game.step(move)
            if game.results:
                break
        self.assertFalse(result.terminated)
        self.assertFalse(game.success())
        self.assertEqual(game.observe()["match_number"], 2)
        self.assertEqual(game.observe()["step"], 0)
        self.assertEqual({p[1]: p[5] for p in game.observe()["planets"] if p[1] >= 0},
                         {0: 10, 1: 10})
        self.assertEqual(game.metrics()["win"], 0.5)
        evidence = {"metrics": game.metrics(), "steps": game.tick, "return": 1.0,
                    "success": False, "terminated": False, "truncated": False}
        validate_metrics(evidence, config)
        evidence["metrics"]["completed_matches"][0] = dict(game.results[0], ships=[30, 30])
        with self.assertRaises(ValueError):
            validate_metrics(evidence, config)
        evidence["metrics"]["completed_matches"][0]["scores"] = [1, 1]
        evidence["metrics"]["win"] = evidence["return"] = 0
        validate_metrics(evidence, config)

    def test_opening_precision(self):
        config = load(TASKS / "orbitwars-duress-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        planet = game.env.state[0].observation.planets[0]
        original = planet[2]
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        planet[2] += 1e-14
        observed = planet[2]
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        self.assertEqual(game.observe()["planets"][0][2], observed)
        planet[2] = original + 0.001
        self.assertNotEqual(game.fingerprint(), config["initial_state_sha256"])
        planet[2] = original
        planet[5] += 1
        self.assertNotEqual(game.fingerprint(), config["initial_state_sha256"])

    def test_visible_opponents(self):
        from opponents import moves

        board = {"step": 0, "angular_velocity": 0.04, "fleets": [],
                 "comet_planet_ids": [], "planets": [
                     [0, 1, 8, 8, 2, 20, 2], [1, -1, 16, 8, 1, 3, 3]]}
        for role in ("navigator", "vanguard", "sentinel"):
            with self.subTest(role=role):
                destinations = {}
                orders = moves(board, 1, role, destinations, 80)
                self.assertEqual(orders, [[0, 0.0, 4]])
                self.assertEqual(moves(board, 1, role, destinations, 80), [])
                self.assertEqual(moves(board, 1, role, {}, 80), orders)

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

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 16)
        cases.append((CONTROL, EXAM / "tests/benchmarks/orbitwars/loss.py", 0))
        cases.append((TASKS / "orbitwars-arena-i01-standard", EXAM / "tests/benchmarks/orbitwars/loss.py", 0))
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
