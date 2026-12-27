"""Exercise original A-Frame controls, immutable task configurations and independent grading."""

from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

EXAM = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXAM / "benchmarks/sortdock"), str(EXAM / "runtime"),
                str(EXAM / "tests/benchmarks/sortdock")]

import instance_schema
from adapter import Adapter, COMMAND
from compare_native import compare
from config_schema import register_instance_schema, validate_instance, validate_spec
from metric_rules import TARGETS, validate_metrics

register_instance_schema(instance_schema)


def task_path(name):
    return EXAM / "tasks/sortdock" / f"sortdock-{name}-i01-standard"


def config(name="inbound"):
    return json.loads((task_path(name) / "tests/instance.json").read_text())


class ContractTests(unittest.TestCase):
    def test_frozen_levels(self):
        for name, (seed, level, _) in TARGETS.items():
            with self.subTest(family=name):
                instance = config(name)
                task = task_path(name)
                self.assertEqual(instance, json.loads((task / "environment/sim/instance.json").read_text()))
                validate_instance(instance)
                self.assertEqual(instance["seed"], seed)
                route = json.loads((task / "solution/route.json").read_text())
                self.assertTrue(all(re.fullmatch(COMMAND, move) for move in route))
                self.assertEqual(sum(m.startswith("click ") for m in route), 8 * level)
                instance["seed"] += 1
                with self.assertRaises(ValueError):
                    validate_instance(instance)

    def test_physical_inputs_only(self):
        for move in ("click 0 0", "drag 799 499 0 12", "walk wa", "walk s", "wait"):
            self.assertRegex(move, f"^{COMMAND}$")
        for move in ("rack0", "pick1", "italy", "drag 800 0 0 0", "click 2 500", "walk ws"):
            self.assertIsNone(re.fullmatch(COMMAND, move))

    def test_score_boundary_and_clock(self):
        final = {
            "steps": 16, "success": True, "terminated": True, "truncated": False, "return": 60,
            "metrics": {"family": "inbound", "done": 4, "total": 4, "seconds": 120, "score": 60,
                        "win": 1, "dock_events": [[2, -10], [3, -10], [4, 20], [8, 20], [12, 20], [16, 20]]},
        }
        validate_metrics(final, config())
        for key, value in (("score", 80), ("seconds", 119), ("done", 3), ("win", 0)):
            incorrect = deepcopy(final)
            incorrect["metrics"][key] = value
            with self.assertRaises(ValueError):
                validate_metrics(incorrect, config())
        final["metrics"]["dock_events"][0][0] = 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config())

    def test_native_expiry(self):
        final = {
            "steps": 1875, "success": False, "terminated": True, "truncated": False, "return": 0,
            "metrics": {"family": "inbound", "done": 0, "total": 4, "seconds": 0,
                        "score": 0, "win": 0, "dock_events": []},
        }
        validate_metrics(final, config())
        final["steps"] -= 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config())


class NativeTests(unittest.TestCase):
    def test_original_page(self):
        compare("inbound")

    def test_wrong_country(self):
        compare("inbound", rejected=True)

    def test_keyboard_camera_and_timer(self):
        instance = config()
        game = Adapter(instance)
        self.addCleanup(game.close)
        validate_spec(game.spec(), instance)
        self.assertEqual(set(game.observe()), {"image_png_base64"})
        self.assertEqual(game.frame().shape, (500, 800, 3))
        position = game.state["position"]
        game.step("walk w")
        self.assertLess(game.state["position"]["z"], position["z"])
        game.step("drag 5 5 790 5")
        self.assertLess(game.state["rotation"]["y"], -89)
        self.assertEqual(game.state["score"], 0)
        self.assertEqual(game.state["seconds"], 120)
        for _ in range(14):
            game.step("wait")
        self.assertEqual(game.state["seconds"], 119)


if __name__ == "__main__":
    unittest.main()
