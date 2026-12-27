"""All four task variants use one native match with its own action limit."""

import json
from pathlib import Path
from runpy import run_path
import unittest


root = Path(__file__).resolve().parents[1]
validate = run_path(str(root / "benchmarks/rocketleague/instance_schema.py"))["validate"]


class MatchBudgetTests(unittest.TestCase):
    def test_independent_continuous_matches(self):
        for family, steps in (("open", 192), ("standard", 156), ("limited-boost", 132), ("sprint", 114)):
            with self.subTest(family=family):
                task = root / "tasks/rocketleague" / f"rocketleague-{family}-i01-standard"
                instance = json.loads((task / "environment/sim/instance.json").read_text())
                self.assertEqual(instance, json.loads((task / "tests/instance.json").read_text()))
                self.assertEqual(instance["max_steps"], steps)
                self.assertEqual(instance["seed"], 42)
                self.assertNotIn("early_stop_policy", instance)
                validate(instance)
                for change in (dict(seed=43), dict(max_steps=steps // 3)):
                    with self.assertRaises(ValueError):
                        validate(dict(instance, **change))


if __name__ == "__main__":
    unittest.main()
