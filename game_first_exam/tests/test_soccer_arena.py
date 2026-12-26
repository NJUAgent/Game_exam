"""Check source collection and formal score evidence without running paid models."""
import gzip
import json
import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/soccer-arena"))
from development_grader import collect
from metric_rules import validate_leg

sys.path.insert(0, str(ROOT / "scripts"))
from run_soccer import finish_series, play_series, sha, verify_replay
from soccer_harbor import exchange


class SourceEvidence(unittest.TestCase):
    def test_offline_verifier_seals_only_regular_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "submission/brain.js"
            target.parent.mkdir()
            rejected = {"status": "no_entry"}
            self.assertEqual(collect(root, root), rejected)
            target.symlink_to(__file__)
            self.assertEqual(collect(root, root), rejected)
            target.unlink()
            for source in (b"", b" \n", b"x" * 65537, b"\xff"):
                target.write_bytes(source)
                self.assertEqual(collect(root, root), rejected)
            source = b"function decide(view) { return {}; }".ljust(65536)
            target.write_bytes(source)
            self.assertEqual(collect(root, root), {"status": "sealed", "source_sha256": sha(source)})
            self.assertEqual((root / "brain.js").read_bytes(), source)

    def test_relay_rejects_unknown_requests_before_contacting_referee(self):
        for message in (["GET", "/opponent", ""], ["POST", "/status", "{}"],
                        ["GET", "/digest", "body"], ["POST", "/brain", "x" * 400001],
                        ["GET", "/brain?seat=1", ""], ["GET", "/status\r\n", ""]):
            with self.subTest(command=message[:2]), self.assertRaises(ValueError):
                exchange(Path("/nonexistent"), json.dumps(message))

    def test_formal_away_score_is_from_submission_seat(self):
        hashes = ["a" * 64, "b" * 64]
        leg = {"schema": "soccer-arena-leg/1.0", "mode": "official", "seed": 7003, "side": "away",
               "half_length_s": 300, "reason": "fulltime", "score": [1, 0], "xg": [0.75, 0.25],
               "shots": [7, 3], "xgd": -0.5, "ticks": 36669, "sim_seconds": 611.15,
               "elapsed_s": 611.16, "source_sha256": hashes, "versions": [1, 1], "policy_failures": {}}
        validate_leg(leg, 7003, "away", hashes)
        validate_leg({**leg, "repeat": 2}, 7003, "away", hashes, repeat=2)
        with self.assertRaises(ValueError):
            validate_leg({**leg, "repeat": 1}, 7003, "away", hashes, repeat=2)
        for changes in ({"elapsed_s": 14}, {"xgd": 0.5}, {"source_sha256": hashes[::-1]},
                        {"versions": [1, 2]}, {"reason": "wall_timeout"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_leg({**leg, **changes}, 7003, "away", hashes)

    def test_live_leg_cannot_credit_an_opponent_policy_change(self):
        hashes = ["a" * 64, "b" * 64]
        leg = {"schema": "soccer-arena-leg/1.0", "mode": "live", "seed": 7003,
               "side": "away", "repeat": 1, "half_length_s": 300, "reason": "fulltime",
               "score": [1, 2], "xg": [0.25, 0.75], "shots": [3, 7], "xgd": 0.5,
               "ticks": 36669, "sim_seconds": 611.15, "elapsed_s": 611.16,
               "source_sha256": hashes, "policy_failures": {}, "versions": [1, 2],
               "version_history": [[{"source_sha256": hashes[0]}],
                                   [{"source_sha256": hashes[1]}, {"source_sha256": "c" * 64}]]}
        validate_leg(leg, 7003, "away", hashes, repeat=1, live=True)
        with self.assertRaises(ValueError):
            validate_leg({**leg, "versions": [2, 2]}, 7003, "away", hashes, repeat=1, live=True)


class MatchTiming(unittest.TestCase):
    def setUp(self):
        self.hashes = ["a" * 64, "b" * 64]
        self.leg = {"schema": "soccer-arena-leg/1.0", "mode": "official", "seed": 7003, "side": "home",
                    "repeat": 1, "half_length_s": 300, "reason": "fulltime", "score": [2, 0],
                    "xg": [1.1, 0.4], "shots": [10, 5], "xgd": 1.1 - 0.4, "ticks": 37723,
                    "sim_seconds": 628.7166666664235, "elapsed_s": 628.72, "source_sha256": self.hashes,
                    "versions": [1, 1], "policy_failures": {}}

    def check_leg(self, leg):
        validate_leg(leg, 7003, leg["side"], self.hashes, repeat=1, live=leg["mode"] == "live")

    def test_native_timing_in_both_modes_and_seats(self):
        for mode in ("official", "live"):
            for side in ("home", "away"):
                leg = dict(self.leg, mode=mode, side=side, xgd=self.leg["xgd"] * (1 if side == "home" else -1),
                           version_history=[[{"source_sha256": h}] for h in self.hashes])
                self.check_leg(leg)
                self.check_leg(dict(leg, ticks=36000, sim_seconds=600, elapsed_s=600))
                for changes in ({"sim_seconds": 0}, {"sim_seconds": 600}, {"sim_seconds": float("nan")},
                                {"ticks": 37724}, {"ticks": 37723.0}, {"ticks": True},
                                {"ticks": 35999, "sim_seconds": 35999 / 60}, {"elapsed_s": 599.99}):
                    with self.subTest(mode=mode, side=side, changes=changes), self.assertRaises(ValueError):
                        self.check_leg({**leg, **changes})

    def check_replay(self, leg, frames, result, *, footer=None, header=None):
        first = {"format": "football-recording/1", "kind": "arena", "side": "home", "seed": 7003,
                 "repeat": 1, "source_sha256": self.hashes, "halfLengthSec": 300, "snapshotHz": 30}
        if not any(row.get("event", {}).get("type") == "timeline" for row in frames):
            sample = {k: leg[k] for k in ("score", "shots", "xg")}
            frames = [{"k": "a", "event": {"type": "timeline", "sample": sample}}, *frames]
        rows = [{**first, **(header or {})}, *frames, {"k": "a", "event": {"type": "end", "result": result}},
                {"k": "end", "result": result if footer is None else footer}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "replay.arena.gz"
            path.write_bytes(gzip.compress("".join(json.dumps(row) + "\n" for row in rows).encode()))
            # Recompute the digest even for corrupt records to exercise semantic checks.
            verify_replay(path, dict(leg, replay_sha256=sha(path.read_bytes())))

    def test_new_matches_require_both_private_order_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            replay = Path(tmp) / "replay.arena.gz"
            for seat in (0, 1):
                replay.with_name(f"orders-{seat}.csv.gz").write_bytes(gzip.compress(b"orders"))
            for bad in (self.leg, dict(self.leg, orders_sha256=["a" * 64] * 2)):
                with self.assertRaisesRegex(ValueError, "orders digest"):
                    verify_replay(replay, bad, require_orders=True)

    def test_last_frame_event_and_footer_must_agree(self):
        key = {"k": "f", "K": 1, "t": 628700, "c": 8999, "g": {"half": 2, "phase": "play", "score": [2, 0]}}
        last = {"k": "f", "t": 17, "c": 1, "g": {"phase": "fulltime"}}
        result = {"reason": "fulltime", "clock": 90, "score": [2, 0], "winner": 0}
        self.check_replay(self.leg, [key, last], result)
        # An even final tick also has a regular snapshot before the terminal snapshot.
        even = dict(self.leg, ticks=38250, sim_seconds=637.4999999997489, elapsed_s=637.51)
        self.check_replay(even, [key, dict(key, t=637500, c=9000, g={**key["g"], "phase": "fulltime"}),
                                 {"k": "f", "t": 0, "c": 0}], result)
        for change in ({"t": 0}, {"c": 0}, {"g": {"phase": "play"}}, {"g": {"phase": "fulltime", "half": 1}},
                       {"g": {"phase": "fulltime", "score": [0, 2]}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check_replay(self.leg, [key, {**last, **change}], result)
        for change in ({"clock": 89.9}, {"score": [0, 2]}, {"winner": 1}, {"reason": "policy_failure"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check_replay(self.leg, [key, last], {**result, **change})
        with self.assertRaises(ValueError):
            self.check_replay(self.leg, [key, last], result, footer=dict(result, clock=0))
        with self.assertRaises(ValueError):
            self.check_replay(self.leg, [key, last], result, header={"halfLengthSec": 20})
        with self.assertRaises(ValueError):
            self.check_replay(dict(self.leg, ticks=37724, sim_seconds=37724 / 60), [key, last], result)

    def test_replay_binds_live_swap_and_final_statistics(self):
        code = "function decide(view) {return {}}"
        stamp = {"simT": 6.2, "clock": 0.7}
        swap = {"k": "a", "event": {"type": "swap", "team": 0, "version": {
            "source": "agent", "code": code, "team": 0, "n": 2, "liveAt": stamp}}}
        record = {"version": 2, "source": "agent", "source_sha256": sha(code.encode()), "live_at": stamp}
        live = dict(self.leg, mode="live", versions=[2, 1],
                    version_history=[[{"source_sha256": self.hashes[0]}, record],
                                     [{"source_sha256": self.hashes[1]}]])
        frame = {"k": "f", "K": 1, "t": 628717, "c": 9000,
                 "g": {"half": 2, "phase": "fulltime", "score": [2, 0]}}
        sample = {"score": [2, 0], "shots": [10, 5], "xg": [1.1, 0.4]}
        timeline = {"k": "a", "event": {"type": "timeline", "sample": sample}}
        end = {"reason": "fulltime", "clock": 90, "score": [2, 0], "winner": 0}
        rows = [swap, timeline, frame]
        self.check_replay(live, rows, end)
        with self.assertRaises(ValueError):
            self.check_replay(live, rows[1:], end)
        with self.assertRaises(ValueError):
            self.check_replay(dict(live, xg=[2.1, 1.4]), rows, end)
        with self.assertRaises(ValueError):
            self.check_replay(dict(live, shots=[10, 4]), rows, end)
        record["source_sha256"] = "f" * 64
        with self.assertRaises(ValueError):
            self.check_replay(live, rows, end)

    def test_early_policy_failure_keeps_its_own_clock(self):
        leg = dict(self.leg, reason="policy_failure", ticks=235, sim_seconds=235 / 60, elapsed_s=3.92,
                   score=[0, 0], policy_failures={"0": "decision errors"})
        frame = {"k": "f", "K": 1, "t": 3917, "c": 42, "g": {"phase": "play", "half": 1, "score": [0, 0]}}
        result = {"reason": "policy_failure", "score": [0, 0], "clock": 0.4, "winner": -1}
        self.check_leg(leg)
        self.check_replay(leg, [frame], result)
        for changes in ({"reason": "fulltime"}, {"policy_failures": {}}, {"ticks": -1},
                        {"sim_seconds": 0}, {"elapsed_s": -1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.check_leg({**leg, **changes})
        with self.assertRaises(ValueError):
            self.check_replay(leg, [frame], dict(result, clock=90))


class SeriesSchedule(unittest.TestCase):
    def test_only_complete_official_schedule_can_rank(self):
        seeds = list(range(7003, 7010))
        rows = [dict(seed=seed, side=side, repeat=repeat, status="fulltime", goals_a=1, goals_b=0,
                     a_xgd=0.0) for seed in seeds for side in ("home", "away") for repeat in (1, 2)]
        official = {"scope": "official"}
        finish_series(official, rows)
        self.assertTrue(official["rankable"])
        self.assertEqual(official["winner"], "draw")
        self.assertEqual(official["a_goal_outcomes"]["wins"], 28)
        for incomplete in (rows[:-1], rows[:-1] + rows[:1],
                           rows[:-1] + [dict(rows[-1], status="infrastructure_error")]):
            result = dict(official)
            finish_series(result, incomplete)
            self.assertFalse(result["rankable"])
            self.assertNotIn("winner", result)
        smoke = dict(scope="smoke", official_seeds=seeds[:1], repeats_per_side=1, single_side="home")
        finish_series(smoke, rows[:1])
        self.assertEqual(smoke["status"], "complete")
        self.assertFalse(smoke["rankable"])

    def test_four_legs_per_seed_with_home_away_mapping_and_complete_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "A.js").write_text("A")
            (out / "B.js").write_text("B")
            def play_leg(node, directory, seed, side, repeat, hashes, image, env):
                status = "policy_failure" if (seed, side, repeat) == (7004, "away", 2) else "fulltime"
                return {"status": status, "seed": seed, "side": side, "repeat": repeat, "goals_a": 0, "goals_b": 0,
                        "a_xgd": repeat * (1 if side == "home" else -0.5) if status == "fulltime" else None}
            seeds = range(7003, 7010)
            with patch("run_soccer.play_leg", side_effect=play_leg) as play:
                rows = play_series("node", out, seeds, 2, "image")
            result = {"scope": "official"}
            finish_series(result, rows)
            completed = result["completed_seeds"]
            self.assertEqual(len(rows), 28)
            self.assertEqual({(row["seed"], row["side"], row["repeat"]) for row in rows},
                             {(seed, side, repeat) for seed in seeds for side in ("home", "away")
                              for repeat in (1, 2)})
            self.assertEqual(completed, [{"seed": seed, "a_xgd": 0.375} for seed in seeds if seed != 7004])
            calls = play.call_args_list
            self.assertEqual(calls[0].args[5], calls[1].args[5][::-1])
            self.assertEqual(calls[0].args[5], calls[2].args[5])
            self.assertEqual(calls[1].args[5], calls[3].args[5])


if __name__ == "__main__":
    unittest.main()
