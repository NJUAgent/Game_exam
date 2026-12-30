"""Exercise the verifier on a short native trace, even on runners without the game."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

EXAM = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(EXAM / "benchmarks/mota"))
from metric_rules import score, TRUE_END, validate_metrics


class ScoringTests(unittest.TestCase):
    def test_floor_credit_and_bonus(self):
        hero = {"floor": "MT1", "highest": 26, "ending": None, "hp": 1000, "atk": 100, "def": 100}
        self.assertAlmostEqual(score(hero), 20 / 49)
        summit = dict(hero, floor="MT50", highest=50, ending=TRUE_END)
        self.assertEqual(score(summit), 1)
        self.assertEqual(score(dict(summit, hp=0)), 0.8)
        self.assertEqual(score(dict(summit, ending=None)), 0.8)
        with self.assertRaises(ValueError):
            score(dict(summit, highest=49))

    def test_rejected_input_and_two_accepted_steps(self):
        # Release 5184, seed 42. Keep the simulator digest independent of the code under test.
        metrics = {
            "family": "finale", "win": 0, "score": 0.0, "tick": 2, "highest": 1, "floor": "MT1",
            "hp": 1000, "atk": 100, "def": 100, "ending": None, "status": "PLAY",
            "trace_sha256": "bc44002c07d724c087fd1bd9d51dae5153b3b259d12f6f9cc19e9b120f14cce9",
        }
        instance = json.loads((EXAM / "tasks/mota/mota-finale-i01-standard/tests/instance.json").read_text())
        final = {
            "metrics": metrics, "steps": 2, "invalid_actions": 1, "return": 0.0,
            "terminated": False, "truncated": False, "success": False,
            "instance_sha256": "3d61f09a06f8dc1bdaf96c07aacb6687e7314691a1b7093c87699fbace7da601",
        }
        rows = [
            {"event": "start", "instance_sha256": final["instance_sha256"]},
            {"event": "request_rejected", "category": "invalid_action", "step": 0},
            {"event": "step", "action": "move:5:11", "step": 1, "request_id": "input-0", "reward": 0.0,
             "state_sha256": "a5e3a13d6c64f9164d7727f19f8bebea5fc749182d26a804469c37361e31b498"},
            {"event": "step", "action": "up", "step": 2, "request_id": "input-1", "reward": 0.0,
             "state_sha256": "2598092f457de6935e40995843a657cb9d249d0425359a86504676939a518ac7"},
            {"event": "final", **final},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "episode.jsonl"

            def verify():
                path.write_text("".join(json.dumps(row) + "\n" for row in rows))
                validate_metrics(final, instance, episode_path=path)

            verify()
            for item, key, value in [(rows[2], "action", "turn"), (rows[3], "request_id", "input-0"),
                                     (rows[3], "reward", 1), (metrics, "hp", 500), (metrics, "score", 1)]:
                with self.subTest(field=key):
                    original = item[key]
                    item[key] = value
                    with self.assertRaises(ValueError):
                        verify()
                    item[key] = original
            rows.pop(2)
            with self.assertRaises(ValueError):
                verify()


if __name__ == "__main__":
    unittest.main()
