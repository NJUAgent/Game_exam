"""Check Wander input, native observations, respawns and sealed progress scores."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

EXAM = Path(__file__).resolve().parents[1]
TASKS = EXAM / "tasks/hookwander"
sys.path[:0] = [str(EXAM / "benchmarks/hookwander"), str(EXAM / "runtime")]

import instance_schema
from adapter import Adapter, parse
from config_schema import register_instance_schema, validate_instance, validate_spec
from grade import grade
from metric_rules import TARGETS, validate_metrics
from server import Game

register_instance_schema(instance_schema)


def task(family):
    return TASKS / f"hookwander-{family}-i01-standard"


def instance(family):
    return json.loads((task(family) / "tests/instance.json").read_text())


def route(family):
    return json.loads((task(family) / "solution/route.json").read_text())


def submit(game, action):
    return game.submit({"action": action, "request_id": str(game.steps), "expected_step": game.steps})


class InputTests(unittest.TestCase):
    def test_relative_mouse_and_key_chords(self):
        self.assertEqual(parse("-2048 2048 wasdjg 60"), [-2048, 2048, "wasdjg", 60])
        self.assertEqual(parse("0 0 - 1"), [0, 0, "-", 1])
        for command in ["aim3", "top2", "run0", "wait", "0 0  1", "1 1 ww 12", "1 2 gw 18",
                        "0 0 g 61", "2049 0 - 60", "0 -2049 w 1", "0 0 w 0", "0 0 7 1", None]:
            with self.subTest(command=command), self.assertRaises(ValueError):
                parse(command)

    def test_tasks(self):
        self.assertEqual(len(TARGETS), 12)
        for family, (start, goal, limit) in TARGETS.items():
            cfg = instance(family)
            validate_instance(cfg)
            self.assertTrue(0 <= start < goal <= 7)
            self.assertEqual(cfg["max_steps"], limit)
            self.assertLess(len(route(family)), limit)
            for key, value in (("seed", 43), ("max_steps", limit + 1),
                               ("early_stop_policy", "reset-on-fall")):
                with self.assertRaises(ValueError):
                    validate_instance(dict(cfg, **{key: value}))


class GameTests(unittest.TestCase):
    def open_game(self, name):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = instance(name)
        game = Game.open(Adapter, self.config, None, Path(folder.name))
        self.addCleanup(game.close)
        validate_spec(game.adapter.spec(), self.config)
        self.assertEqual(list(game.observe()["observation"]), ["image_png_base64"])
        self.assertEqual(game.adapter.fingerprint(), self.config["initial_state_sha256"])
        return game

    def test_respawn_preserves_progress(self):
        game = self.open_game("vault")
        controls = route("ledge") + ["0 0 w 60"] * 3 + ["40 5 dj 12", "0 60 g 12", "-40 -65 - 1"]
        for action in controls:
            self.assertFalse(submit(game, action)["done"])
        self.assertEqual(game.adapter.state["falls"], 1)
        self.assertEqual(game.adapter.state["checkpoint"], 1)
        self.assertAlmostEqual(game.reward, 1 / 7)
        game.finalize("agent_finished")
        result = grade(game.final, self.config, validate_metrics)
        self.assertEqual(result["primary_score"], 1 / 7)
        self.assertFalse(result["success"])
        for name, value in (("checkpoint_share", 1), ("hits", [[2, 1]]), ("hits", [[1, 1], [1, 2]]),
                            ("hits", [[1, 9999]]), ("frames", 0), ("falls", -1)):
            altered = deepcopy(game.final)
            altered["metrics"][name] = value
            with self.subTest(name=name), self.assertRaises(ValueError):
                grade(altered, self.config, validate_metrics)

    def test_native_input_and_exam_finish(self):
        game = self.open_game("ledge")
        for action in route("ledge"):
            result = submit(game, action)
        self.assertTrue(result["done"])
        self.assertEqual(game.final["reason"], "policy_stop")
        self.assertFalse(game.final["terminated"])
        self.assertEqual(grade(game.final, self.config, validate_metrics)["primary_score"], 1)

    def test_wall_clock(self):
        game = self.open_game("ledge")
        game.started -= 601
        self.assertTrue(game.observe()["done"])
        self.assertEqual(game.final["reason"], "time_limit")
        self.assertEqual(grade(game.final, self.config, validate_metrics)["primary_score"], 0)


if __name__ == "__main__":
    unittest.main()
