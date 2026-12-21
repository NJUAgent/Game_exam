"""OpenRA contract regression tests. No Docker, network, or model required."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "game_first_exam/benchmarks/openra_rl"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HOME),
                str(ROOT / "shared/connection")]
import score_exam
from config_schema import validate_instance
from evaluate import read_reply, REPLY_LIMIT
from game_schemas import register_schemas
from instance_schema import GROUPS, MAP_UID, SEEDS, schedule_hash
from match_evidence import check_lobby, check_replay
from metric_rules import grade_rows, validate_metrics
from prepare_games import load_suite
import program


def setUpModule():
    register_schemas()


TASK = score_exam.tc.task_dir(score_exam.NAME, score_exam.TASKS)
SPEC = json.loads((TASK / "tests/instance.json").read_bytes())


def records():
    return [
        dict(group=group, seed=seed, ticks=200, result="win", win=True,
             kills_cost=5000, deaths_cost=0, kd_ratio=5000.0, assets_value=10000, cash=0,
             program_sha256="a" * 64, replay_sha256=f"{i * 3 + j:064x}")
        for i, group in enumerate(GROUPS) for j, seed in enumerate(SEEDS)
    ]


def grade(rows):
    # A constant fixture lets us test weighting and accounting without importing the game.
    rubric = SimpleNamespace(compute_composite_score_from_games=lambda batch: 87.5)
    with patch.dict(sys.modules, {"openra_rl_util.rubrics": rubric}):
        return grade_rows(SPEC, rows)


def invalid(row):
    return dict(group=row["group"], seed=row["seed"], ticks=4, invalid=True, failure="invalid_reply",
                program_sha256=row["program_sha256"], replay_sha256=row["replay_sha256"])


def lobby(group="turtle", seed=9011):
    return (f"\x08SyncInfo\nClient@1:\n\tSlot: Multi1\n\tBot: rl-agent\n"
            f"Client@2:\n\tSlot: Multi0\n\tBot: {group}\nSlot@Multi0:\n"
            f"GlobalSettings:\n\tMap: {MAP_UID}\n\tRandomSeed: {seed}\n").encode()


class ExamTest(unittest.TestCase):
    def test_frozen_task(self):
        load_suite("openra-rl-exam")
        self.assertEqual(score_exam.ATTEMPTS, 3)
        self.assertEqual(score_exam.tc.digest(TASK), (TASK / "DIGEST").read_text().strip())
        self.assertEqual(SPEC, json.loads((TASK / "environment/sim/instance.json").read_bytes()))
        self.assertEqual(SPEC["native"]["groups"], ["turtle", "normal", "rush"])
        self.assertEqual(SPEC["native"]["seeds"], [9011, 9029, 9041])
        self.assertEqual(SPEC["metric_spec"]["success_label"], "won_all_matches")
        validate_instance(SPEC)

    def test_frozen_parameters(self):
        for key in ("seed", "max_steps", "initial_state_sha256", "family"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_instance({**SPEC, key: 27 if key in ("seed", "max_steps") else "altered"})
        for key, value in (("seed", 999), ("seeds", [9011]), ("seeds", [9011.0, 9029, 9041]),
                           ("groups", ["turtle", "normal", "normal"]), ("map_uid", "0" * 40),
                           ("engine_commit", "0" * 40), ("max_wall_time_s", 1), ("max_ticks", 2),
                           ("sample", True)):
            wrong = deepcopy(SPEC)
            wrong["native"][key] = value
            wrong["initial_state_sha256"] = schedule_hash(wrong["native"])
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_instance(wrong)

    def test_only_final_lobby_with_two_correct_seats_counts(self):
        header = lobby()
        check_lobby(header, "turtle", 9011)
        for wrong in (header + lobby("normal"), lobby(seed=9029), lobby(""), header.replace(b"Multi1", b"Multi0"),
                      header.replace(MAP_UID.encode(), b"1" * 40), b""):
            with self.assertRaises(ValueError):
                check_lobby(wrong, "turtle", 9011)

    def test_closed_replay_requires_actual_players(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "example.orarep"
            header = lobby() + b"\tStartGame\0Root:\n\tMapUid: " + MAP_UID.encode() + b"\n\tMapTitle: Singles\n"
            players = b"Player@0:\n\tIsBot: True\n\tBotType: turtle\nPlayer@1:\n\tIsBot: True\n\tBotType: rl-agent\n\tOutcome: Lost\n"
            p.write_bytes(header + players)
            self.assertEqual(len(check_replay(p, "turtle", 9011, "lose")), 64)
            with self.assertRaises(ValueError):
                check_replay(p, "turtle", 9011, "win")
            for bad in (b"", players.replace(b"turtle", b"normal"), players.replace(b"True", b"False")):
                p.write_bytes(header + bad)
                with self.assertRaises(ValueError):
                    check_replay(p, "turtle", 9011)

    def test_exact_schedule_and_single_submission(self):
        rows = records()
        for batch in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1],
                      rows[:-1] + [dict(rows[-1], program_sha256="b" * 64)],
                      rows[:-1] + [dict(rows[-1], replay_sha256=rows[0]["replay_sha256"])]):
            with self.assertRaises(ValueError):
                grade(batch)

    def test_bad_evidence(self):
        for change in ({"ticks": 30001}, {"ticks": False}, {"ticks": None}, {"deaths_cost": -5},
                       {"kills_cost": 1.5}, {"kd_ratio": float("nan")}, {"assets_value": -1},
                       {"win": False}, {"invalid": True}, {"win": 1}, {"cash": -1}):
            rows = records()
            rows[0].update(change)
            with self.subTest(change=change), self.assertRaises((TypeError, ValueError)):
                grade(rows)
        rows = records()
        del rows[0]["ticks"]
        with self.assertRaises((ValueError, KeyError)):
            grade(rows)

    def test_wins_and_score_are_independent(self):
        metrics = grade(records())
        self.assertEqual(metrics["exam_score"], 87.5)
        self.assertEqual(metrics["wins"], 9)
        self.assertEqual(metrics["win_rate"], 1)
        final = {"metrics": dict(metrics, evidence_sha256="e" * 64), "steps": 9, "success": True,
                 "reason": "native_terminated", "return": 87.5}
        validate_metrics(final, SPEC)
        with self.assertRaises(ValueError):
            validate_metrics(dict(final, success=False), SPEC)

    def test_invalid_is_zero_and_never_a_win(self):
        rows = records()
        rows[0] = invalid(rows[0])
        metrics = grade(rows)
        self.assertAlmostEqual(metrics["exam_score"], 87.5 * 8 / 9)
        self.assertEqual(metrics["invalid"], 1)
        self.assertEqual(metrics["turtle_wins"], 2)
        validate_metrics({"metrics": dict(metrics, evidence_sha256="e" * 64), "steps": 9,
                          "success": False, "reason": "native_terminated",
                          "return": metrics["exam_score"]}, SPEC)
        rows[0]["win"] = True
        with self.assertRaises(ValueError):
            grade(rows)

    def test_missing_submission_must_be_all_invalid(self):
        rows = [dict(invalid(r), program_sha256="missing") for r in records()]
        self.assertEqual(grade(rows)["exam_score"], 0)
        rows[0] = dict(records()[0], program_sha256="missing")
        with self.assertRaises(ValueError):
            grade(rows)

    def test_reply_limits(self):
        import time
        sock = SimpleNamespace(settimeout=lambda _: None, recv=lambda size: b"x" * size)
        self.assertIsNone(read_reply(sock, time.monotonic() + 1))
        with self.assertRaises(TimeoutError):
            read_reply(sock, time.monotonic() - 1)
        self.assertEqual(REPLY_LIMIT, 1048576)
        left, right = socket.socketpair()
        with left, right:
            left.sendall(b"[]\n")
            self.assertEqual(read_reply(right, time.monotonic() + 1), [])

    def test_last_in_budget_observation(self):
        first = SimpleNamespace(done=False, tick=20, map_info=SimpleNamespace(map_name="Singles"),
                                units=[SimpleNamespace(type="mcv")], model_dump=lambda **kw: {})
        @contextmanager
        def connect():
            yield lambda *_: []
        modules = {
            "openra_env.models": SimpleNamespace(OpenRAAction=lambda commands: commands),
            "openra_rl_util.rubrics": SimpleNamespace(compute_game_metrics=lambda obs: {"ticks": obs.tick,
                                                   "result": "win", "win": True}),
        }
        with patch.dict(sys.modules, modules), patch.object(program.time, "monotonic", return_value=100.0):
            for tick, win in ((30000, True), (30001, False)):
                end = SimpleNamespace(done=True, tick=tick, result="win")
                result = program.play(SimpleNamespace(step=lambda _: end), first, SPEC["native"], connect, 0)
                self.assertEqual(result["win"], win)
                self.assertEqual(result["ticks"], 30000 if win else 20)
                self.assertEqual(result["result"], "win" if win else "timeout")

    def test_empty_jobs(self):
        out = score_exam.score([])
        self.assertFalse(out["complete"])
        self.assertIsNone(out["score_100"])
        self.assertEqual(out["missing"], {TASK.name: 3})

    def test_official_attempts_and_void_replacement(self):
        metrics = grade(records())
        good = dict(metrics, steps=9, result_valid=True, primary_score=87.5, success=1, **{"return": 87.5})
        with tempfile.TemporaryDirectory() as tmp:
            def job(key, rw):
                directory = Path(tmp) / key
                trial = directory / "trial"
                trial.mkdir(parents=True)
                lock = {"task": {"name": TASK.name, "digest": score_exam.tc.digest(TASK)}, "agent": {"name": "test"}}
                (directory / "lock.json").write_text(json.dumps({"trials": [lock]}))
                (trial / "lock.json").write_text(json.dumps(lock))
                (trial / "result.json").write_text(json.dumps({"id": key, "task_name": TASK.name,
                                                             "verifier_result": {"rewards": rw}}))
                return directory
            a, b, c, d = [job(k, good) for k in "abcd"]
            void = job("void", {"infra_error": 1, "result_valid": False})
            self.assertIsNone(score_exam.score([a, b, void])["score_100"])
            result = score_exam.score([a, b, void, c])
            self.assertEqual(result["score_100"], 87.5)
            self.assertEqual(result["observed"]["wins"], 27)
            self.assertEqual(result["by_opponent"]["rush"]["matches"], 9)
            self.assertEqual(len(result["void"]), 1)
            for jobs in ([a, a], [a, b, c, d]):
                with self.assertRaises(ValueError):
                    score_exam.score(jobs)
            for k in ("primary_score", "return", "success", "rush_win_rate", "rush_wins", "steps"):
                with self.subTest(k=k), self.assertRaises(ValueError):
                    score_exam.score([job(k, dict(good, **{k: 0}))])


if __name__ == "__main__":
    unittest.main()
