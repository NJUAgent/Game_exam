"""Score bands, native game over, and evidence consistency."""
from pathlib import Path
from runpy import run_path
import unittest


source = Path(__file__).resolve().parents[1] / "benchmarks/pacman/metric_rules.py"
validate = run_path(str(source))["validate_metrics"]


class PacmanScores(unittest.TestCase):
    def check(self, score, fraction, deaths=0, reason=None):
        win = score >= 2000
        if reason is None:
            reason = "native_terminated" if deaths else ("policy_stop" if win else "agent_finished")
        validate({"metrics": {"seed": 42, "score": score, "score_fraction": fraction,
                              "deaths": deaths, "success": int(win)},
                  "success": win, "terminated": bool(deaths), "reason": reason, "return": score}, {"seed": 42})

    def test_partial_score_survives_game_over(self):
        for score, expected in ((0, 0.0), (120, 0.0), (190, 0.0), (200, 0.1), (1190, 0.5),
                                (1800, 0.9), (2000, 1.0), (2150, 1.0)):
            self.check(score, expected)
            self.check(score, expected, 1)

    def test_reject_wrong_source_of_stop(self):
        with self.assertRaises(ValueError):
            self.check(2000, 1.0, reason="native_terminated")
        with self.assertRaises(ValueError):
            self.check(1800, 0.9, reason="policy_stop")
        with self.assertRaises(ValueError):
            self.check(2000, 1.0, deaths=1, reason="policy_stop")

    def test_reject_inflated_band(self):
        with self.assertRaises(ValueError):
            self.check(1190, 0.6)


if __name__ == "__main__":
    unittest.main()
