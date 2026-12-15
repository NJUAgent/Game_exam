"""Each kickoff must carry a plausible native result and budget."""

from pathlib import Path
from runpy import run_path
import unittest


source = Path(__file__).resolve().parents[1] / "benchmarks/rocketleague/metric_rules.py"
validate = run_path(str(source))["validate_metrics"]


class KickoffTests(unittest.TestCase):
    def check(self, **changes):
        row = dict(seed=42, goals_for=0, goals_against=0, steps=38, boosts=16)
        row.update(changes)
        metrics = dict(periods=[row], goals_for=0, goals_against=0, goal_share=0.0,
                       success=0, current_steps=0, current_boosts=0)
        validate({"steps": row["steps"], "success": False, "return": 0.0,
                  "terminated": False, "metrics": metrics}, {"family": "sprint"})

    def test_invalid_budget_seed_or_draw(self):
        self.check()
        for bad in (dict(steps=37), dict(boosts=17), dict(seed=43), dict(goals_against=-1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(**bad)


if __name__ == "__main__":
    unittest.main()
