"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import sys
import tempfile
import tomllib
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/balatro"
sys.path[:0] = [str(EXAM / "benchmarks/balatro"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "balatro-reserve-i01-standard"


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
    def test_deck_stake_matrix(self):
        suite = tomllib.loads((ROOT / "configs/game_suites/balatro.toml").read_text())
        expected = {(deck, stake) for deck in ("RED", "CHECKERED", "PLASMA")
                    for stake in ("WHITE", "RED", "BLACK")}
        self.assertEqual(len(suite["tasks"]), len(expected))
        self.assertEqual(len(instance_schema.RUNS), len(expected))
        cells = set()
        for row in suite["tasks"]:
            task = TASKS / row["name"]
            config = load(task)
            validate_instance(config)
            self.assertEqual(config["family"], row["family"])
            self.assertEqual(config["max_steps"], 480)
            self.assertEqual(config["metric_spec"]["reducer"], "family_macro")
            self.assertEqual(tomllib.loads((task / "task.toml").read_text())["agent"]["timeout_sec"], 600)
            seed, deck, stake = instance_schema.RUNS[row["family"]]
            self.assertEqual(seed, config["seed"])
            self.assertIn(f"{deck.title()} Deck run on {stake.title()} Stake",
                          (task / "instruction.md").read_text())
            cells.add((deck, stake))
        self.assertEqual(cells, expected)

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

    def test_exponential_progress(self):
        scores = [instance_schema.progress_score(n) for n in range(25)]
        self.assertEqual((scores[0], scores[24]), (0, 1))
        self.assertEqual(scores[12], 3 / 15)
        self.assertEqual(scores[21], (2 ** 3.5 - 1) / 15)
        increments = [b - a for a, b in zip(scores, scores[1:])]
        for first, later in zip(increments, increments[1:]):
            self.assertGreater(later, first)
        for first, later in zip(increments, increments[6:]):
            self.assertAlmostEqual(later, 2 * first)
        for invalid in (-1, 25, 2.5, True):
            with self.assertRaises(ValueError):
                instance_schema.progress_score(invalid)

    def test_partial_credit(self):
        config = load(CONTROL)
        _, deck, stake = instance_schema.RUNS[config["family"]]
        for n, phase in [(0, "GAME_OVER"), (1, "SHOP"), (12, "GAME_OVER"), (23, "SELECTING_HAND"),
                         (24, "ROUND_EVAL")]:
            with self.subTest(count=n, phase=phase):
                won = n == 24
                metrics = dict(blinds_cleared=n, scores=[500] * n, targets=[500] * n,
                               stake=stake, deck=deck, plays=n+2, phase=phase,
                               progress=instance_schema.progress_score(n), native_win=won, win=int(won))
                final = {"metrics": metrics, "steps": 180, "success": won, "truncated": False,
                         "return": sum(instance_schema.progress_score(i+1) - instance_schema.progress_score(i)
                                       for i in range(n)), "terminated": won or phase == "GAME_OVER"}
                validate_metrics(final, config)
                if 0 < n < 24:
                    with self.assertRaises(ValueError):
                        validate_metrics(dict(final, metrics=dict(metrics, progress=n/24)), config)
                    with self.assertRaises(ValueError):
                        validate_metrics({**final, "return": n/24}, config)
                for change in ({"progress": 0.75}, {"stake": "invalid"}, {"native_win": not won},
                               {"targets": [510] * n if n else [510]}):
                    with self.assertRaises(ValueError):
                        validate_metrics(dict(final, metrics=dict(metrics, **change)), config)

    def test_boss_loss_preserves_earned_blinds(self):
        config = load(CONTROL)
        _, deck, stake = instance_schema.RUNS[config["family"]]
        m = dict(blinds_cleared=23, scores=[500] * 23, targets=[500] * 23, stake=stake,
                 deck=deck, plays=42, phase="GAME_OVER", progress=instance_schema.progress_score(23), ante=8,
                 native_win=True, win=0)
        final = {"metrics": m, "steps": 214, "success": False, "truncated": False,
                 "return": instance_schema.progress_score(23), "terminated": True}
        validate_metrics(final, config)
        for wrong in ({"progress": 1.0}, {"ante": 7}, {"win": 1}, {"phase": "ROUND_EVAL"}):
            with self.assertRaises(ValueError):
                validate_metrics(dict(final, metrics=dict(m, **wrong)), config)

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 9)
        cases.append((CONTROL, EXAM / "tests/benchmarks/balatro/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertEqual(final["metrics"]["blinds_cleared"], 24 * expected)
                self.assertLessEqual(final["steps"], 480)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
