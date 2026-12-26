"""Exercise the same sealed series on the arena and report sides."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import run_codingame_arena as arena
    import report_codingame_scores as report


def fixture(path, exam):
    config = json.loads((arena.GAME / "exams.json").read_text())[exam]
    n = config["seats"]
    track = {1: "one", 2: "two", 3: "three"}[n]
    entrants, proofs, cases = [], [], []
    for i in range(n):
        policy = path / f"policy-{i}.py"
        policy.write_text(f"print({i})")
        digest = hashlib.sha256(policy.read_bytes()).hexdigest()
        entrants.append(dict(file=policy.name, sha256=digest))
        cutoff = dict(trial=f"author-{i}", reason="agent_end", elapsed_s=499, stopped_s=500, budget_s=600)
        proofs.append(dict(trial=cutoff["trial"], completed_practice_matches=1,
                           source_sha256=digest, cutoff=cutoff))
    if n == 1:
        (path / "cases").mkdir()
        for i in range(20):
            file = path / "cases" / f"case-{i + 1:03d}.json"
            arena.save(file, {"testIn": str(i + 1)})
            cases.append(hashlib.sha256(file.read_bytes()).hexdigest())
    roster = dict(exam=exam, revision=config["revision"], track=track, purpose="practice_then_submit",
                  tested_seats=n, minimum_games=20, entrants=entrants, practice_proofs=proofs,
                  seeds=list(range({1: 0, 2: 10, 3: 4}[n])), case_sha256=cases,
                  case_targets=[50 if exam == "selenia" else None] * len(cases))
    arena.save(path / "roster.json", roster)
    rows, receipts = [], []
    for i, scheduled in enumerate(arena.scheduled_matches(roster)):
        directory = path / f"match-{i:03d}"
        directory.mkdir()
        scores = {}
        for seat, player in enumerate(scheduled["order"]):
            (directory / f"launched-{seat}").write_text(entrants[player]["sha256"])
            scores[str(seat)] = 1 if n == 1 else 20 - player * 10
        game = dict(scores=scores, views=[str(i)], uinput=[f"seed={scheduled['seed']}"])
        if n == 2 and i == 0:
            game["summaries"] = ["Timeout!"]
        if exam == "selenia":
            game["metadata"] = '{"points":"20"}'
        raw = json.dumps(game).encode()
        (directory / "game.json").write_bytes(raw)
        receipts.append(arena.match_receipt(directory, i, scheduled, entrants, raw))
        rows.append(arena.native_result(exam, i, scheduled, raw))
    arena.save(path / "evidence.json", dict(schema=arena.EVIDENCE_SCHEMA, matches=receipts,
               roster_sha256=hashlib.sha256((path / "roster.json").read_bytes()).hexdigest()))
    arena.save(path / "results.json", rows)
    arena.save(path / "summary.json", arena.series_summary(entrants, rows))
    return rows


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def test_blockout_rejects_conflicting_or_incomplete_rows(self):
        rows = fixture(self.path, "blockout")

        def grade():
            return report.make_report("one", ["A"], [self.path])

        self.assertEqual(grade()["exam_results"]["blockout"]["points"], [100])
        self.assertIsNone(grade()["points"])
        for field, value in (("scores", [0]), ("scores", [True]), ("credit", [0.0]),
                             ("native_points", 0.0), ("timeout", True), ("target", 1),
                             ("ranks", [2]), ("winners", []), ("replay", rows[1]["replay"])):
            with self.subTest(field=field, value=value):
                arena.save(self.path / "results.json", [{**rows[0], field: value}, *rows[1:]])
                with self.assertRaisesRegex(ValueError, field):
                    grade()
        for invalid in (rows[:-1], [rows[1], *rows[1:]], [*rows, rows[0]]):
            arena.save(self.path / "results.json", invalid)
            with self.assertRaises(ValueError):
                grade()

    def test_ambiguous_results_and_stale_summary(self):
        rows = fixture(self.path, "blockout")
        original = json.dumps(rows)
        ambiguous = original.replace('"scores": [1]', '"scores": [0], "scores": [1]', 1)
        (self.path / "results.json").write_text(ambiguous)
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            report.make_report("one", ["A"], [self.path])
        arena.save(self.path / "results.json", rows)
        summary = self.path / "summary.json"
        arena.save(summary, {**json.loads(summary.read_text()), "mean_credit": [0.95]})
        with self.assertRaisesRegex(ValueError, "summary mean_credit"):
            report.make_report("one", ["A"], [self.path])

    def test_native_seed_and_score_validation(self):
        plan = dict(seed=1, order=[0, 1])
        game = dict(scores={"0": 4, "1": 2}, views=["frame"], uinput=["seed=1"])
        for change in (dict(uinput=["seed=2"]), dict(uinput=["seed=1", "seed=2"]),
                       dict(views=[]), dict(failCause="failure"), dict(scores={"0": 4}),
                       dict(scores={"0": True, "1": 2})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                arena.native_result("ants", 0, plan, json.dumps({**game, **change}))
        with self.assertRaisesRegex(ValueError, "Missing native optimization score"):
            arena.score_solo_game("selenia", {"scores": {"0": 1}}, 100)

    def test_missing_or_swapped_evidence(self):
        fixture(self.path, "selenia")

        def grade():
            return report.make_report("one", ["A"], [self.path])

        self.assertEqual(grade()["exam_results"]["selenia"]["points"], [40])
        for name in ("match-000/game.json", "match-000/launched-0", "policy-0.py",
                     "cases/case-001.json", "evidence.json", "roster.json", "summary.json"):
            with self.subTest(name=name):
                file = self.path / name
                original = file.read_bytes()
                file.unlink()
                with self.assertRaises(OSError):
                    grade()
                file.write_bytes((self.path / "match-001/game.json").read_bytes()
                                 if name.endswith("game.json") else b"{}")
                with self.assertRaises((KeyError, ValueError)):
                    grade()
                file.write_bytes(original)

    def test_three_seats_are_bound_to_ordered_policies(self):
        rows = fixture(self.path, "knights")

        def grade():
            return report.make_report("three", ["A", "B", "C"], [self.path])

        self.assertEqual(grade()["exam_results"]["knights"]["points"], [100, 50, 0])
        arena.save(self.path / "results.json", [rows[1], rows[0], *rows[2:]])
        with self.assertRaises(ValueError):
            grade()
        arena.save(self.path / "results.json", rows)
        seat = self.path / "match-000/launched-0"
        seat.write_bytes(seat.with_name("launched-1").read_bytes())
        with self.assertRaisesRegex(ValueError, "policy"):
            grade()

    def test_score_report_keeps_margin_and_win_credit_separate(self):
        rows = fixture(self.path, "ants")
        revision = json.loads((self.path / "roster.json").read_text())["revision"]
        scales = self.path / "scales.json"
        arena.save(scales, {"schema": "codingame-margin/1.0",
                            "games": {"ants": dict(revision=revision, scale=10, calibration="test")}})
        command = [sys.executable, str(SCRIPTS / "report_codingame_scores.py"), "--track", "two",
                   "--entrant", "A", "--entrant", "B", "--margin-calibration", str(scales), str(self.path)]
        result = json.loads(subprocess.check_output(command))
        self.assertIsNone(result["points"])
        self.assertIsNone(result["margin_points"])
        exam = result["exam_results"]["ants"]
        self.assertEqual(exam["points"], [100, 0])
        self.assertEqual(exam["margin_points"], [75, 25])
        self.assertEqual(exam["margin_seeds"], 9)
        self.assertEqual(exam["native_mean_gaps"], [[None, 10], [-10, None]])
        rows[0]["timeout"] = False
        arena.save(self.path / "results.json", rows)
        rejected = subprocess.run(command, capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(rejected.stdout, b"")
        self.assertIn(b"conflicting timeout", rejected.stderr)
