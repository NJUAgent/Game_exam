"""Public scoreboard examples and forgery checks."""

from pathlib import Path
from runpy import run_path
import unittest


source = Path(__file__).resolve().parents[1] / "benchmarks/rocketleague/metric_rules.py"
validate = run_path(str(source))["validate_metrics"]


class MatchScoreTests(unittest.TestCase):
    def grade(self, outcomes, fraction, **changes):
        rows = [dict(seed=42 + i, goals_for=int(x == "W"), goals_against=int(x == "L"),
                     steps=38 if x == "D" else 30, boosts=16)
                for i, x in enumerate(outcomes)]
        own, against = outcomes.count("W"), outcomes.count("L")
        done = len(rows) == 3
        win = done and own > against
        metrics = dict(periods=rows, goals_for=own, goals_against=against, goal_share=fraction,
                       success=int(win), current_steps=0, current_boosts=0)
        metrics.update(changes)
        validate(dict(metrics=metrics, steps=sum(row["steps"] for row in rows), success=win,
                      terminated=done, **{"return": own - against}), {"family": "sprint"})

    def test_complete_match(self):
        for result, score in (("WWW", 1.0), ("WWL", 2/3), ("WLL", 1/3),
                              ("DLW", 0.5), ("LLL", 0.0), ("DDD", 0.0)):
            self.grade(result, score)

    def test_early_stop(self):
        self.grade("", 0.0)
        self.grade("W", 1/3)
        with self.assertRaises(ValueError):
            self.grade("W", 1.0)

    def test_inconsistent_scoreboard(self):
        with self.assertRaises(ValueError):
            self.grade("WWL", 2/3, goals_against=0)


if __name__ == "__main__":
    unittest.main()
