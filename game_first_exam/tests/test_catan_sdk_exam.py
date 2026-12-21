"""Catan schedule, scoring and independent trial tests. No game dependencies required."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "game_first_exam/benchmarks/catan_sdk"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HOME),
                str(ROOT / "shared/connection")]
import engine
import score_exam
from config_schema import validate_instance
from game_schemas import register_schemas
from instance_schema import GROUPS, MATCHES, NATIVE, PER_GROUP, SEEDS, schedule, schedule_hash
from match_evidence import BOARDS
from metric_rules import check_summary, grade_rows, points, validate_metrics
from prepare_games import load_suite
from evaluate import read_reply, REPLY_LIMIT

TASK = score_exam.tc.task_dir(score_exam.NAME, score_exam.TASKS)
SPEC = json.loads((TASK / "tests/instance.json").read_bytes())


def setUpModule():
    register_schemas()


def records():
    return [
        dict(group=g, seed=seed, seat=seat, order=order, program_sha256="a" * 64,
             game_id=str(uuid.UUID(int=i)), replay_sha256=f"{i:064x}", win=True, place=1,
             setup=2, limit=10, vp=10, turns=60, turn_limit=False)
        for i, (g, seed, seat, order) in enumerate(schedule(NATIVE))
    ]


def invalid(r, digest="a" * 64):
    return dict(group=r["group"], seat=r["seat"], seed=r["seed"], order=r["order"],
                program_sha256=digest, invalid=True, failure="invalid_init")


def verdict(rows):
    metrics = grade_rows(SPEC, rows)
    return dict(metrics, steps=80, result_valid=1, primary_score=metrics["exam_score"],
                success=int(metrics["wins"] == 80), **{"return": metrics["exam_score"]})


class ExamTests(unittest.TestCase):
    def test_frozen_task(self):
        load_suite("catan-exam")
        self.assertEqual(score_exam.ATTEMPTS, 3)
        self.assertEqual(score_exam.PLAN["version"], "3.0.0")
        self.assertEqual(score_exam.tc.digest(TASK), (TASK / "DIGEST").read_text().strip())
        self.assertEqual(tomllib.loads((TASK / "task.toml").read_text())["agent"]["timeout_sec"], 1800)
        self.assertEqual(SPEC, json.loads((TASK / "environment/sim/instance.json").read_bytes()))
        self.assertEqual(SPEC["native"], NATIVE)
        validate_instance(SPEC)
        self.assertNotIn(SPEC["seed"], SEEDS)
        self.assertEqual(hashlib.sha256((HOME / "city_bot.py").read_bytes()).hexdigest(),
                         NATIVE["citybot_sha256"])

    def test_private_exam(self):
        from set_agent_egress import HOSTS

        env = TASK / "environment"
        meta = tomllib.loads((TASK / "task.toml").read_text())
        self.assertEqual(meta["agent"]["network_mode"], "allowlist")
        self.assertEqual(meta["agent"]["allowed_hosts"], HOSTS)
        self.assertEqual(meta["verifier"]["network_mode"], "no-network")
        self.assertEqual(meta["verifier"]["environment_mode"], "separate")
        self.assertEqual((env / ".dockerignore").read_text().splitlines(), ["*", "!example.py", "!Dockerfile"])
        for path in (env / "Dockerfile", env / "worker/Dockerfile"):
            build = path.read_text()
            self.assertIn("COPY --from=sdk /sdk/catan/engine/ /sdk/catan/engine/", build)
            self.assertNotRegex(build, r"city_bot|submissions|instance\.json|instance_schema|match_evidence|/sdk/catan/ ")
        public = [(TASK / name).read_text() for name in ("instruction.md", "task.toml", "environment/example.py")]
        for seed in SEEDS:
            self.assertNotIn(str(seed), "\n".join(public))

    def test_engine_entry(self):
        with patch("engine.subprocess.run") as launch:
            engine.build_runtime()
        command = launch.call_args.args[0]
        self.assertIn("upstream=" + engine.schema.SOURCE_URL + "#" + NATIVE["source_commit"], command)
        self.assertIn(engine.schema.RUNTIME_IMAGE, command)

    def test_balanced_schedule(self):
        matches = list(schedule(NATIVE))
        self.assertEqual(len(matches), len(set(matches)))
        self.assertEqual(len(matches), MATCHES)
        self.assertEqual(len(set(BOARDS.values())), 8)
        self.assertEqual(set(BOARDS), set(SEEDS))
        self.assertEqual(PER_GROUP, {"CCC": 32, "CCD": 16, "CCH": 16, "DDC": 16})
        self.assertEqual(Counter(r[2] for r in matches), {s: 20 for s in range(4)})
        for g in GROUPS:
            group = [r for r in matches if r[0] == g]
            self.assertEqual(Counter(r[1] for r in group), {s: PER_GROUP[g] // 8 for s in SEEDS})
            self.assertEqual(Counter(r[2] for r in group), {s: PER_GROUP[g] // 4 for s in range(4)})
            for _, seed, seat, order in group:
                self.assertEqual(order[seat], "X")
                self.assertEqual(sorted(order.replace("X", "")), sorted(g))
            for char in set(g):
                self.assertEqual([sum(r[3][s] == char for r in group) for s in range(4)],
                                 [PER_GROUP[g] // 4 * g.count(char)] * 4)
                if g.count(char) == 1:
                    relative = Counter((r[3].index(char) - r[2]) % 4 for r in group)
                    self.assertEqual(sorted(relative.values()), [5, 5, 6])

    def test_only_frozen_exam_runs(self):
        import program

        with self.assertRaises(ValueError):
            engine.schema.validate(NATIVE)
        for change in ({"games": 1}, {"groups": ["CCC"]}, {"citybot_sha256": "0" * 64}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                next(program.run({**NATIVE, **change}, None, None))

    def test_parameters_cannot_be_rehashed(self):
        for key, value in [("seed", 999), ("max_steps", 40), ("initial_state_sha256", "0"*64),
                           ("family", "changed")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_instance({**SPEC, key: value})
        for key, value in [("seed", float(SPEC["seed"])), ("seeds", list(reversed(SEEDS))),
                           ("citybot_version", "other"), ("citybot_sha256", "0" * 64),
                           ("weights_pct", dict.fromkeys(GROUPS, 25)),
                           ("groups", ["CCC"]), ("max_turns", 501), ("target_vp", 7),
                           ("seat_pairs", [[0, 0]] * 8), ("singleton_seats", []), ("sample", False)]:
            bad = deepcopy(SPEC)
            bad["native"][key] = value
            bad["initial_state_sha256"] = schedule_hash(bad["native"])
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_instance(bad)

    def test_game_points_and_weighted_partial_credit(self):
        self.assertEqual(points(dict(win=True, vp=11)), 100)
        self.assertEqual(points(dict(win=False, vp=2)), 0)
        self.assertEqual(points(dict(win=False, vp=9)), 21.875)
        self.assertEqual(points(dict(win=False, vp=11)), 25)
        rows = records()
        rows[0].update(win=False, place=2, vp=6)
        rows[1].update(win=False, place=1, vp=9, turns=501, turn_limit=True)
        rows[2] = invalid(rows[2])
        m = grade_rows(SPEC, rows)
        self.assertEqual(m["CCC_score"], (2900 + 12.5 + 21.875) / 32)
        self.assertEqual(m["exam_score"], (7700 + 12.5 + 21.875) / 80)
        self.assertEqual(m["CCC_win_rate"], 29 / 32)
        self.assertEqual(m["win_rate"], 77 / 80)
        self.assertEqual([m[k] for k in ("wins", "losses", "turn_limits", "invalid")], [77, 1, 1, 1])
        final = {"steps": 80, "reason": "native_terminated", "return": m["exam_score"],
                 "metrics": dict(m, evidence_sha256="c"*64), "success": False}
        validate_metrics(final, SPEC)
        with self.assertRaises(ValueError):
            validate_metrics(dict(final, success=True), SPEC)

    def test_opponent_weights_and_independent_submissions(self):
        weights = {"CCC": 40, "CCD": 20, "CCH": 20, "DDC": 20}
        self.assertEqual(SPEC["native"]["weights_pct"], weights)
        jobs = {}
        for group, expected in weights.items():
            with self.subTest(group=group):
                rows = records()
                for row in rows:
                    if row["group"] != group:
                        row.update(win=False, place=4, vp=2)
                rewards = verdict(rows)
                self.assertEqual(rewards["exam_score"], expected)
                self.assertEqual(rewards["win_rate"], PER_GROUP[group] / 80)
                check_summary(rewards)
                with self.assertRaises(ValueError):
                    check_summary(dict(rewards, exam_score=25))
                jobs[group] = self.job(group, rewards)
        result = score_exam.score([jobs["CCC"], jobs["CCH"], jobs["DDC"]])
        self.assertEqual(result["weights_pct"], weights)
        self.assertEqual(result["score_100"], 26.7)
        self.assertEqual(result["observed"]["win_rate"], 64 / 240)
        self.assertEqual(result["by_opponent"]["CCH"]["mean_score"], 100 / 3)

    def test_partial_groups_and_last_place(self):
        # Cover every possible count of completed games and wins in a group.
        for n in range(PER_GROUP["CCC"] + 1):
            for wins in range(n + 1):
                rows = records()
                for i in range(wins, n):
                    rows[i].update(win=False, vp=2, place=4)
                for i in range(n, PER_GROUP["CCC"]):
                    rows[i] = invalid(rows[i])
                with self.subTest(completed=n, wins=wins):
                    check_summary(grade_rows(SPEC, rows))
        m = grade_rows(SPEC, records())
        for change in (dict(CCC_mean_vp=10.01), dict(CCC_place=1.0625)):
            with self.assertRaises(ValueError):
                check_summary(dict(m, **change))

    def test_reject_wrong_schedule_or_evidence(self):
        rows = records()
        for bad in (rows[:-1], rows + rows[:1], rows[::-1], rows[:-1] + rows[:1]):
            with self.assertRaises(ValueError):
                grade_rows(SPEC, bad)
        for changes in [dict(seed=float(SEEDS[0])), dict(seat=False), dict(order="CCCX"), dict(vp=2), dict(vp=-1),
                        dict(vp=999), dict(vp=10.0), dict(win=1), dict(place=4), dict(setup=9),
                        dict(turn_limit=1), dict(turn_limit=True), dict(turns=0), dict(turns=501),
                        dict(turns=20000), dict(invalid=True), dict(program_sha256="b"*64),
                        dict(replay_sha256=rows[1]["replay_sha256"]), dict(game_id=rows[1]["game_id"])]:
            with self.subTest(changes=changes), self.assertRaises((TypeError, ValueError)):
                grade_rows(SPEC, [dict(rows[0], **changes)] + rows[1:])
        del rows[0]["turn_limit"]
        with self.assertRaises(ValueError):
            grade_rows(SPEC, rows)

    def test_missing_program_and_invalid_rows(self):
        rows = [invalid(r, "missing") for r in records()]
        m = grade_rows(SPEC, rows)
        self.assertEqual((m["exam_score"], m["wins"], m["invalid"]), (0, 0, 80))
        for change in [dict(win=True), dict(seat=False), dict(failure="unexpected"), dict(invalid=False)]:
            with self.assertRaises(ValueError):
                grade_rows(SPEC, [dict(rows[0], **change)] + rows[1:])

    def test_reply_bounds(self):
        import time
        from types import SimpleNamespace
        sock = SimpleNamespace(recv=lambda size: b"x" * size, settimeout=lambda _: None)
        self.assertEqual(REPLY_LIMIT, 1048576)
        self.assertIsNone(read_reply(sock, time.monotonic() + 10))
        with self.assertRaises(TimeoutError):
            read_reply(sock, time.monotonic() - 1)

    def test_missing_results_have_no_total(self):
        out = score_exam.score([])
        self.assertEqual(out["missing"], {TASK.name: 3})
        self.assertIsNone(out["score_100"])
        self.assertIsNone(out["observed"])

    def job(self, name, rewards, *, digest=None, agent="example"):
        folder = Path(self.tmp.name) / name
        trial = folder / "trial"
        trial.mkdir(parents=True)
        entry = {"agent": {"name": agent}, "task": {"name": TASK.name,
                 "digest": digest or score_exam.tc.digest(TASK)}}
        (folder / "lock.json").write_text(json.dumps({"trials": [entry]}))
        (trial / "lock.json").write_text(json.dumps(entry))
        data = {"id": name, "task_name": TASK.name, "verifier_result": {"rewards": rewards}}
        (trial / "result.json").write_text(json.dumps(data))
        return folder

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_balanced_aggregate_and_void(self):
        good = verdict(records())
        zero = verdict([invalid(r) for r in records()])
        a, b, c = self.job("a", good), self.job("b", zero), self.job("c", good)
        v = self.job("void", {"infra_error": 1, "result_valid": 0})
        self.assertFalse(score_exam.score([a, b, v])["complete"])
        for jobs in [[v, a, b, c], [a, b, c, v]]:
            result = score_exam.score(jobs)
            self.assertEqual(result["score_100"], 66.7)
            self.assertEqual(len(result["void"]), 1)
            self.assertEqual(result["observed"]["matches"], 240)
            self.assertEqual(result["observed"]["wins"], 160)
            self.assertEqual(result["observed"]["invalid"], 80)
            self.assertEqual(result["by_opponent"]["CCC"]["matches"], 96)
            self.assertEqual(result["by_opponent"]["CCD"]["matches"], 48)
        for jobs in ([a, a], [a, b, c, self.job("d", good)], [a, self.job("other", good, agent="other")],
                     [self.job("old", good, digest="old")]):
            with self.assertRaises(ValueError):
                score_exam.score(jobs)

    def test_inconsistent_rewards(self):
        good = verdict(records())
        for i, key in enumerate(("success", "steps", "primary_score", "return", "CCC_wins",
                                 "CCH_win_rate", "exam_score", "wins", "DDC_score", "CCC_mean_vp")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                score_exam.score([self.job(str(i), dict(good, **{key: 0}))])
        del good["CCC_win_rate"]
        with self.assertRaises(ValueError):
            score_exam.score([self.job("missing", good)])

    def test_evidence_cannot_change_after_grading(self):
        good = verdict(records())
        job = self.job("mutated", good)
        evidence = job / "trial/artifacts/evidence"
        evidence.mkdir(parents=True)
        (evidence / "results.jsonl").write_text("\n".join(json.dumps(invalid(r)) for r in records()))
        with self.assertRaises(ValueError):
            score_exam.score([job])


if __name__ == "__main__":
    unittest.main()
