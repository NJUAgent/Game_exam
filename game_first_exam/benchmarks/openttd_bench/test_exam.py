"""Local OpenTTD-Bench scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("openttd-bench-o1-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):

    def test_partial_sdl_capture_is_never_decoded_or_published(self):
        from tempfile import TemporaryDirectory
        from replay import _complete_png

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "world.png"
            # A mid-chunk read has raised a Pillow SyntaxError in O3 I03.
            for tail in (b"", b"G'X", b"\x00\x00\x00\x00IEND", b"IEND\xaeB\x60"):
                path.write_bytes(b"\x89PNG\r\n\x1a\n" + tail)
                self.assertIsNone(_complete_png(path))

    def test_verifier_return_reaches_game_records(self):
        from game_reports import grading_issue
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from verify import main

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            live = {"success": 0, "exam_score": 0.0}
            final = {"success": False, "steps": 1, "return": 0.0, "metrics": live}
            (root / "data/final.json").write_text(json.dumps(final))
            verdict = {"success": 0, "steps": 1, "return": 0.0, "primary_score": 0.0,
                       "native_metrics": live, "result_valid": True}
            paths = {"/logs/verifier": root / "verifier", "/data/final.json": root / "data/final.json",
                     "/tests/instance.json": TASK / "tests/instance.json"}
            with patch("verify.Path", side_effect=paths.__getitem__), patch("verify.grade", return_value=verdict):
                main()
            rw = json.loads((root / "verifier/reward.json").read_text())
            self.assertIsNone(grading_issue(rw, verdict, final, "exam_score", rw))
            rw.pop("return")
            self.assertIsNotNone(grading_issue(rw, verdict, final, "exam_score", rw))

    def test_async_terminal_save(self):
        import importlib.util
        import lzma
        import tempfile
        from unittest.mock import patch
        module = importlib.util.spec_from_file_location("rail_native", HERE / "server.py")
        server = importlib.util.module_from_spec(module)
        module.loader.exec_module(server)
        complete = b"OTTX" + bytes(4) + lzma.compress(b"native world")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "engine.sav"
            target = Path(directory) / "terminal.sav"
            source.write_bytes(complete[:-8])
            with self.assertRaises(TimeoutError):
                server.publish_terminal_save(source, target, 0)
            self.assertFalse(target.exists())

            def finish_write(_):
                self.assertFalse(target.exists())
                source.write_bytes(complete)

            with patch.object(server.time, "sleep", side_effect=finish_write) as wait:
                server.publish_terminal_save(source, target)
                wait.assert_called_once()
            self.assertEqual(target.read_bytes(), complete)
            self.assertFalse(target.with_suffix(".partial").exists())


    def test_distinct_control_clock(self):
        from score_exam import phase_seconds
        interval = {"started_at": "2026-01-01T01:00:00+00:00", "finished_at": "2026-01-01T01:20:00+00:00"}
        self.assertEqual(phase_seconds({"agent": interval}, "agent"), 1200)
        self.assertIsNone(phase_seconds({}, "agent"))
        interval["finished_at"] = "2026-01-01T00:00:00+00:00"
        with self.assertRaises(ValueError):
            phase_seconds({"agent": interval}, "agent")


if __name__ == "__main__":
    unittest.main()
