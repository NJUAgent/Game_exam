"""Replay the three advanced series with the policy pinned by both containers."""

import json
import os
from pathlib import Path
import sys
import unittest

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "game_first_exam/benchmarks/connectfour"
TASKS = ROOT / "game_first_exam/tasks/connectfour"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"),
                str(BENCH / "threat"), str(BENCH)]

from adapter import Adapter
from files_image import copied
from metric_rules import validate_metrics
from opponent import DEPTHS, OPENINGS


class ThreatSearchTests(unittest.TestCase):
    def play(self, task, route, expected):
        instance = json.loads((task / "tests/instance.json").read_text())
        self.assertEqual(instance, json.loads((task / "environment/sim/instance.json").read_text()))
        game = Adapter(instance)
        try:
            self.assertEqual(game.fingerprint(), instance["initial_state_sha256"])
            # The losing control always drops in the leftmost open column.
            for steps in range(1, instance["max_steps"] + 1):
                column = route[steps - 1] if route else game.legal("player_0")[0]
                event = game.step(str(column))
                if event.terminated or event.truncated:
                    break
            metrics = game.metrics()
            series = [*metrics["completed"], metrics]
            self.assertEqual(tuple(m["moves"][1]["column"] for m in series), OPENINGS)
            self.assertEqual(metrics["win_rate"], expected)
            outcome = "win" if expected else "loss"
            self.assertEqual([m["outcome"] for m in series], [outcome] * 3)
            self.assertLessEqual(steps, instance["max_steps"])
            if expected == 1:
                self.assertEqual(steps, len(route))
            result = {"steps": steps, "metrics": metrics, "success": game.success(),
                      "return": sum(m["native_rewards"][0] for m in series),
                      "terminated": event.terminated, "truncated": event.truncated}
            validate_metrics(result, instance)
            if expected == 1:
                series[0]["moves"][1]["column"] = 0
                with self.assertRaisesRegex(ValueError, "opponent"):
                    validate_metrics(result, instance)
        finally:
            game.close()

    def test_search_series(self):
        self.assertEqual(DEPTHS, {"search-seven": 7, "search-nine": 9, "search-ten": 10})
        for family in DEPTHS:
            with self.subTest(family=family):
                task = TASKS / f"connectfour-{family}-i01-standard"
                for folder, target in (("environment/sim", "/srv"), ("tests", "/tests")):
                    sources = copied(task / folder / "Dockerfile")
                    self.assertEqual(sources[f"{target}/opponent.py"], BENCH / "threat/opponent.py")
                route = json.loads((task / "solution/route.json").read_text())
                self.play(task, route, 1)
                self.play(task, None, 0)


if __name__ == "__main__":
    unittest.main()
