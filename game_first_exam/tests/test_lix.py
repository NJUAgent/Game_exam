"""Exercise the frozen tasks through Game and compare with native Lix --verify."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / f"game_first_exam/{part}") for part in ("benchmarks/lix", "runtime")]

from adapter import Adapter
import instance_schema
from config_schema import register_instance_schema
from grade import grade
from metric_rules import validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)


class LixTest(unittest.TestCase):
    def episodes(self):
        for task in sorted((ROOT / "game_first_exam/tasks/lix").glob("*-standard")):
            instance = json.loads((task / "tests/instance.json").read_text())
            assets = task / "environment/sim"
            self.assertEqual((task / "tests/level.txt").read_bytes(), (assets / "level.txt").read_bytes())
            yield task, instance, assets

    def test_frozen_references_match_native_replay(self):
        engine = Path(os.environ.get("LIX_HOME", "/opt/lix")) / "bin/lix"
        for task, instance, assets in self.episodes():
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as output:
                record = Path(output)
                replay = record / "lix-replay.txt"
                with patch.dict(os.environ, {"LIX_REPLAY_PATH": str(replay)}):
                    game = Game.open(Adapter, instance, assets, record)
                try:
                    self.assertIsNone(game.final)
                    opening = game.observe()["observation"]
                    self.assertEqual(opening, game.observe()["observation"])
                    self.assertEqual(opening["tick"], 45)
                    self.assertEqual(opening["in_hatch"], instance["initial"])
                    self.assertEqual(game.adapter.frame().shape[-1], 3)
                    actions = json.loads((task / "solution/actions.json").read_text())
                    for step, action in enumerate(actions):
                        obs = game.submit({"action": action, "expected_step": step, "request_id": str(step)})
                        self.assertTrue(obs["observation"]["accepted"])
                    verdict = grade(game.final, instance, validate_metrics)
                    self.assertEqual(verdict["primary_score"], 100)
                    self.assertEqual(verdict["success"], 1)
                    metrics = verdict["native_metrics"]
                    stdout = subprocess.check_output(
                        [engine, "--verify", replay], cwd=game.adapter.workspace.name, text=True,
                    )
                    native = next(line.split(",") for line in stdout.splitlines() if line.startswith("(OK),"))
                    self.assertEqual(list(map(int, native[-4:])),
                                     [metrics["saved"], instance["required"], metrics["skills_used"], metrics["tick"]])
                    self.assertIsNone(json.loads((record / "recording.json").read_text())["render_error"])
                    self.assertGreater((record / "replay.mp4").stat().st_size, 0)
                    print(task.name, verdict["primary_score"], len(actions), native[-4:])
                finally:
                    game.close()

    def test_partial_rescue_scores_without_native_success(self):
        task, instance, assets = next(self.episodes())
        self.assertEqual(instance["family"], "gap-crossing")
        with tempfile.TemporaryDirectory() as output:
            game = Game.open(Adapter, instance, assets, output)
            try:
                actions = json.loads((task / "solution/actions.json").read_text())
                for step, action in enumerate(actions):
                    game.submit({"action": action, "expected_step": step, "request_id": str(step)})
                    if game.adapter.metrics()["saved"] > 0:
                        break
                game.finalize("agent_finished")
                verdict = grade(game.final, instance, validate_metrics)
                self.assertEqual(verdict["success"], 0)
                self.assertAlmostEqual(verdict["primary_score"], 100 / 7)
                self.assertEqual(verdict["return"], 1)
                game.final["metrics"]["rescue_score"] = 100
                with self.assertRaisesRegex(ValueError, "rescue score"):
                    grade(game.final, instance, validate_metrics)
            finally:
                game.close()

    def test_invalid_action_and_failure(self):
        for task, instance, assets in self.episodes():
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as output:
                game = Game.open(Adapter, instance, assets, output)
                try:
                    start = game.observe()
                    with self.assertRaises(InvalidAction):
                        game.submit({"action": "WAIT 16", "expected_step": 0, "request_id": "syntax"})
                    self.assertEqual(game.steps, 0)
                    invalid = {"action": "ASSIGN BUILDER 999", "expected_step": 0, "request_id": "illegal"}
                    rejected = game.submit(invalid)
                    self.assertFalse(rejected["observation"]["accepted"])
                    self.assertEqual(rejected["observation"]["tick"], start["observation"]["tick"])
                    self.assertEqual(rejected, game.submit(invalid))
                    for step in range(1, 81):
                        if game.final:
                            break
                        game.submit({"action": "WAIT 15", "expected_step": step, "request_id": str(step)})
                    game.finalize("agent_finished")
                    self.assertEqual(grade(game.final, instance, validate_metrics)["primary_score"], 0)
                    self.assertEqual(game.final["invalid_actions"], 1)
                finally:
                    game.close()


if __name__ == "__main__":
    unittest.main()
