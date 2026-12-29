"""Run against the actual frozen sim image, including the native Qt process."""
import configparser
from contextlib import closing
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path[:0] = ["/srv", str(Path(__file__).resolve().parents[1] / "runtime")]
from adapter import Adapter
from grade import grade
from metric_rules import validate_metrics
from server import Game, InvalidAction


INSTANCE = json.loads(Path("/srv/instance.json").read_text())
WATER = ["3 10 R", "7 10 U", "7 9 R", "11 9 U", "9 8 L", "4 5 L", "3 5 D", "3 8 R",
         "6 8 U", "6 4 R", "8 8 U", "11 8 L", "8 4 R", "8 8 U", "8 4 R"]


class CampaignTest(unittest.TestCase):
    def test_all_native_openings_and_wrap(self):
        levels = configparser.ConfigParser(interpolation=None)
        levels.read("/opt/katomic/share/katomic/levels/default_levels.dat")
        self.assertEqual(levels.getint("LevelSet", "LevelCount"), 83)
        with closing(Adapter(INSTANCE, None)) as game:
            for number in range(1, 84):
                native = levels[f"Level{number}"]
                obs = game.observe()
                self.assertEqual(obs["level"], number)
                self.assertEqual(obs["board"], [native[f"feld_{i:02}"] for i in range(15)])
                target = [native[f"mole_{i}"] for i in range(15) if f"mole_{i}" in native]
                self.assertEqual(obs["target"], [row.ljust(max(map(len, target)), ".") for row in target])
                self.assertFalse(game.step("SKIP").terminated)
            self.assertEqual(game.observe()["level"], 1)
            metrics = game.metrics()
            self.assertEqual(len(metrics["levels"]), 83)
            self.assertEqual(metrics["campaign_score"], 0)
            self.assertTrue(all(row["assembly_score"] == 0 for row in metrics["levels"]))

    def test_resume_replay_restart_and_cutoff(self):
        with tempfile.TemporaryDirectory() as tmp, closing(Game.open(Adapter, INSTANCE, None, tmp, 3600)) as game:
            def send(action):
                step = game.steps
                return game.submit({"request_id": str(step), "action": action, "expected_step": step})["observation"]

            opening = game.observe()["observation"]
            self.assertIsNone(game.spec()["max_steps"])
            start = game.started
            for invalid in ("SELECT 0", "SELECT 84", "SELECT -1", "SELECT 1 2", "reset"):
                with self.assertRaises(InvalidAction):
                    send(invalid)
            self.assertEqual(game.steps, 0)
            partial = send(WATER[0])
            self.assertNotEqual(opening["board"], partial["board"])
            self.assertEqual(send("SKIP")["level"], 2)
            self.assertEqual(send("SELECT 1")["board"], partial["board"])
            self.assertEqual(send("RESTART")["board"], opening["board"])
            for action in WATER[:6]:
                send(action)
            send("SELECT 83")
            self.assertEqual(send("SKIP")["moves"], 6)
            for action in WATER[6:]:
                result = send(action)
            self.assertEqual((result["level"], result["last_solved"], result["completed"]), (2, 1, [1]))
            self.assertFalse(game.observe()["done"])
            first = game.adapter.metrics()["first_clears"]
            send("SELECT 1")
            for action in WATER:
                send(action)
            self.assertEqual(game.reward, 1)
            self.assertEqual(game.adapter.metrics()["first_clears"], first)
            self.assertEqual(game.started, start)
            game.started -= 3601
            self.assertTrue(game.observe()["done"])
            self.assertEqual(game.final["reason"], "time_limit")
            result = grade(game.final, INSTANCE, validate_metrics)
            self.assertEqual(result["primary_score"], round(100 / 83, 6))
            self.assertEqual(result["native_metrics"]["native_moves"], 31)
            for key, value in (("first_clears", first + first), ("completed_count", 2), ("campaign_score", 100.0)):
                forged = copy.deepcopy(game.final)
                forged["metrics"][key] = value
                with self.assertRaises(ValueError):
                    grade(forged, INSTANCE, validate_metrics)


if __name__ == "__main__":
    unittest.main()
