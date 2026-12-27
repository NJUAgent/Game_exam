"""Continuous-match scores and independent checks of the native goal history."""

from pathlib import Path
from runpy import run_path
import unittest


source = Path(__file__).resolve().parents[1] / "benchmarks/rocketleague/metric_rules.py"
validate = run_path(str(source))["validate_metrics"]
INSTANCE = {"seed": 42, "max_steps": 114}


def result(sequence, share, *, complete=True):
    own = against = 0
    goals = []
    for i, team in enumerate(sequence, 1):
        own += int(team == "F")
        against += int(team == "A")
        goals.append({"step": i * 12, "goals_for": own, "goals_against": against})
    win = complete and own > against
    metrics = dict(seed=42, goals=goals, goals_for=own, goals_against=against,
                   goal_share=share, success=int(win), native_terminal=False)
    return {"metrics": metrics, "steps": INSTANCE["max_steps"] if complete else 90,
            "reason": "step_limit" if complete else "agent_finished",
            "success": win, "return": own - against, "terminated": False}


class MatchScoreTests(unittest.TestCase):
    def test_final_shares(self):
        for sequence, share in (("FFFF", 1.0), ("FAF", 2/3), ("AAF", 1/3),
                                ("AF", 0.5), ("AAA", 0.0), ("", 0.0)):
            with self.subTest(sequence=sequence):
                validate(result(sequence, share), INSTANCE)

    def test_quitting_with_lead(self):
        validate(result("F", 0.0, complete=False), INSTANCE)
        with self.assertRaises(ValueError):
            validate(result("F", 1.0, complete=False), INSTANCE)

    def test_no_native_whistle_or_reset(self):
        for key, value in (("terminated", True), ("reason", "policy_stop"),
                           ("steps", 113), ("return", 2.0)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                final = result("FAF", 2/3)
                final[key] = value
                validate(final, INSTANCE)
        for key, value in (("seed", 43), ("native_terminal", True),
                           ("goals_for", 0), ("goals_against", False)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                final = result("FAF", 2/3)
                final["metrics"][key] = value
                validate(final, INSTANCE)

    def test_bad_goal_history(self):
        for change in (dict(step=12), dict(step=115), dict(goals_for=0),
                       dict(goals_against=2), dict(goals_against=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                final = result("FA", 0.5)
                final["metrics"]["goals"][1].update(change)
                validate(final, INSTANCE)


if __name__ == "__main__":
    unittest.main()
