"""Local Science Birds Novelty scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("science-birds-novelty-easy-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_gpi_ready_respects_startup_budget(self):
        from unittest.mock import Mock, patch
        from adapter import _ready_for_new_set

        for error in (None, TimeoutError):
            with self.subTest(error=error), patch("adapter.monotonic", return_value=12.0):
                client = Mock()
                conn = client.server_socket
                conn.gettimeout.return_value = 30.0
                client.ready_for_new_set.side_effect = error
                if error:
                    with self.assertRaises(TimeoutError):
                        _ready_for_new_set(client, 90)
                else:
                    _ready_for_new_set(client, 90)
                self.assertEqual([c.args[0] for c in conn.settimeout.call_args_list], [78, 30])
                client.ready_for_new_set.assert_called_once_with()
                with self.assertRaises(TimeoutError):
                    _ready_for_new_set(client, 12)
                client.ready_for_new_set.assert_called_once_with()

    def test_shot_score_cap(self):
        from score_exam import fraction
        for state, raw, expected in (("WON", 0, 1), ("LOST", 5000, .2), ("PLAYING", 15000, .4)):
            metrics = {"native_state": state, "native_level_score": raw}
            self.assertEqual(fraction(TASK.name, metrics, {}, TASK, "success"), expected)


if __name__ == "__main__":
    unittest.main()
