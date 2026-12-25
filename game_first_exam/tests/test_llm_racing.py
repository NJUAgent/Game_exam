"""Run with a frozen llm_racing engine built by npm ci && node native/build.cjs."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "game_first_exam/benchmarks/llm_racing"
os.environ.setdefault("RACING_ENGINE", str(BENCH))
sys.path[:0] = [str(BENCH), str(ROOT / "scripts")]
from adapter import ENGINE, digest, drive
from grader import select
from metric_rules import score
from practice import Practice
from racing_leaderboard import rank


class RacingTests(unittest.TestCase):
    def test_timed_unlimited_native_practice(self):
        source = (BENCH / "kit/baseline-driver.js").read_text()
        cfg = {"development_s": 1800, "practice_tracks": ["silverstone"], "practice_seed": 1}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            start = root / "start.json"
            start.write_text(json.dumps({"utc": time.time()}))
            p = Practice(cfg, root, root / "cache")
            for i in range(11):
                b = {"source": source, "track": "silverstone", "request_id": str(i)}
                r = p.run("practice", b)
                self.assertAlmostEqual(r["classification"][0]["lapTime"], 158.4898240790778)
            self.assertEqual(p.run("practice", b)["practice_used"], 11)
            self.assertEqual(len((root / "practice.jsonl").read_text().splitlines()), 11)
            self.assertIn("speed", r["telemetry"])
            with self.assertRaises(ValueError):
                p.run("validate", {**b, "track": "spa"})
            with self.assertRaises(ValueError):
                p.run("validate", b)
            start.write_text(json.dumps({"utc": time.time() - 1801}))
            with self.assertRaises(ValueError):
                p.run("practice", {**b, "request_id": "expired"})

    def test_driver_feedback_and_deleted_finish(self):
        source = (BENCH / "kit/baseline-driver.js").read_bytes()
        check = drive(source, "validate", "silverstone", 1)
        self.assertTrue(check["ok"])
        self.assertEqual(check["usage"]["steps"], 500)
        self.assertEqual(check["classification"][0]["status"], "TIME UP")
        self.assertIsNone(check["classification"][0]["lapTime"])
        self.assertNotIn("telemetry", check)

        missing = b"export function step() { return {throttle: 1, brake: 0} }"
        failure = drive(missing, "validate", "silverstone", 1)["classification"][0]
        self.assertEqual((failure["status"], failure["strikes"]), ("DNF: ECU FAILURE", 3))
        self.assertIn("steer", failure["errors"][0])

        # A complete lap can have a raw time and a successful client check but no valid time.
        wide = source.replace(b"LATERAL_ACCEL = 12", b"LATERAL_ACCEL = 20")
        result = drive(wide, "practice", "silverstone", 1)
        lap, = result["classification"]
        self.assertTrue(result["ok"])
        self.assertEqual(lap["status"], "FINISHED")
        self.assertGreater(lap["offTracks"], 0)
        self.assertFalse(lap["lap"]["valid"])
        self.assertIsNone(lap["lapTime"])
        self.assertEqual(score([lap])["valid_track_count"], 0)

    def test_native_official_time_and_failure(self):
        source = (BENCH / "kit/baseline-driver.js").read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            a = drive(source, "official", "proto-ring", 2026, temp)
            b = drive(source, "official", "proto-ring", 2026, temp)
            self.assertEqual(a, b)
            row, = a["classification"]
            self.assertAlmostEqual(row["lapTime"], 91.92589398993404)
            self.assertEqual(a["stateHash"], "769f95d9b97eb52f")
            self.assertEqual(digest(source), row["driverHash"])
            crash, = drive(source, "official", "spa", 2026, temp)["classification"]
            self.assertEqual(crash["status"], "DNF: CRASHED")
            self.assertEqual(score([row, crash]), {"valid_track_count": 1, "official_total_s": None})
            ecu, = drive(b"export {", "official", "proto-ring", 2026, temp)["classification"]
            self.assertEqual(ecu["status"], "DNF: ECU FAILURE")
            self.assertIsNone(ecu["lapTime"])

    def test_lap_time_must_agree_with_native_finish(self):
        valid = {"status": "FINISHED", "lap": {"valid": True, "time": 12.5}, "lapTime": 12.5}
        deleted = {"status": "FINISHED", "lap": {"valid": False, "time": 14}, "lapTime": None}
        for count in (2, 6):
            tracks = [valid] * count
            self.assertEqual(score(tracks), {"valid_track_count": count, "official_total_s": 12.5 * count})
            tracks[0] = {**valid, "lapTime": None}
            with self.assertRaises(ValueError):
                score(tracks)
            # Reject even if the claimed aggregate was lowered to match the missing time.
            with self.assertRaises(ValueError):
                rank([{"status": "INCOMPLETE", "tracks": tracks, "valid_track_count": count - 1}])

        for row in [
            {**valid, "lapTime": 12.6}, {**deleted, "lapTime": 14},
            {**deleted, "lap": None}, {**deleted, "lap": {"time": 14}},
            {**deleted, "lap": {"valid": 0, "time": 14}},
            {**valid, "lap": {"valid": True, "time": True}, "lapTime": 1},
            {**deleted, "status": "TIME UP"}, {**valid, "status": "DNF: CRASHED"},
            {**valid, "status": "NO ENTRY", "lapTime": None},
            {"status": "RUNNING", "lap": None, "lapTime": None},
            {"status": "NO ENTRY", "lap": None},
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                score([row])
        for value in [None, True, 0, -1, "12", float("inf"), float("nan")]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                score([{**deleted, "lap": {"valid": False, "time": value}}])

    def test_untimed_terminal_results(self):
        for status in ("NO ENTRY", "TIME UP", "DNF: CRASHED", "DNF: STALLED", "DNF: ECU FAILURE"):
            row = {"status": status, "lap": None, "lapTime": None}
            with self.subTest(status=status):
                self.assertEqual(score([row]), {"valid_track_count": 0, "official_total_s": None})
                with self.assertRaises(ValueError):
                    score([{**row, "lapTime": 1}])
        empty = {"status": "NO ENTRY", "lap": None, "lapTime": None}
        self.assertEqual(len(rank([{"status": "NO ENTRY", "tracks": [empty] * 6}])["no_entry"]), 1)
        with self.assertRaises(ValueError):
            rank([{"status": "NO ENTRY", "tracks": [{**empty, "lapTime": 12}]}])

    def test_fallback(self):
        clean = b"clean"
        ev = {"clean": [digest(clean)], "last_source": "clean", "clock": {"exception": "AgentTimeoutError"}}
        self.assertEqual(select(b"unfinished", b"starter", ev), (clean, "last_clean_practice"))
        self.assertEqual(select(clean, b"starter", ev), (clean, "final_file"))
        self.assertEqual(select(b"starter", b"starter", ev), (b"", "no_entry"))
        ev["clock"]["exception"] = None
        self.assertEqual(select(b"unfinished", b"starter", ev), (b"unfinished", "final_file"))
        invalid_lap = {"lapTime": None, "lap": {"valid": False, "time": 15}, "status": "FINISHED"}
        self.assertIsNone(score([invalid_lap])["official_total_s"])

    def test_rank_prefers_valid_count_then_average(self):
        deleted = {"lapTime": None, "lap": {"valid": False, "time": 1}, "status": "FINISHED"}

        def entry(agent, times):
            laps = [{"lapTime": t, "lap": {"valid": True, "time": t}, "status": "FINISHED"} for t in times]
            return {"agent": agent, "status": "COMPLETE" if len(laps) == 6 else "INCOMPLETE",
                    "valid_track_count": len(laps), "tracks": laps + [deleted] * (6 - len(laps))}

        rows = [entry("partial faster", [20, 10]), entry("zero", []),
                entry("full", [200] * 6), entry("partial slower", [16, 16]),
                entry("partial tied", [15, 15]), {"status": "NO ENTRY"}, {"status": "INVALID"}]
        board = rank(rows)
        self.assertEqual([(r["agent"], r["rank"], r["mean_valid_lap_s"]) for r in board["ranked"]],
                         [("full", 1, 200), ("partial faster", 2, 15), ("partial tied", 2, 15),
                          ("partial slower", 4, 16), ("zero", 5, None)])
        self.assertIsNone(board["no_entry"][0]["rank"])
        self.assertIsNone(board["invalid"][0]["rank"])
        with self.assertRaisesRegex(ValueError, "disagree"):
            rank([{**rows[0], "valid_track_count": 5}])


if __name__ == "__main__":
    unittest.main()
