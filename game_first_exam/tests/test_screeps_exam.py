"""Local rubric and Harbor evidence tests. No credentials, network or engine required."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "game_first_exam/benchmarks/screeps"
sys.path.insert(0, str(HOME))
import score_exam as exam
from config_schema import validate_instance
from instance_schema import ISSUE_TICK, ROOMS, TEAM_SHA256, assignment, objective, targets
from run_exam import new_schedule
from metric_rules import validate_metrics
from prepare_games import load_suite

FIRST = next(iter(exam.QUESTIONS))


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def evidence(instance, turn, number, digest):
    # Full credit in O1, incomplete controller in O2, missing road in O3.
    room = instance["env_id"]
    layout = ROOMS[room]
    goal = targets(room, number)
    level = 1 if layout["family"] == "coordinate" else 2
    progress = 100 if level == 1 else 0
    delivered = goal["deliveries"] or [50, 50]
    a, _ = goal["upgrades"]
    upgraded = [50, 50] if level == 1 else [a, 200 - a]
    checkpoint = None
    if layout["work"]:
        checkpoint = dict(ticks=299, delivered=delivered, upgraded=[a, 199 - a], built=0)
    fraction = objective(room, level, progress, delivered, upgraded, number=number, checkpoint=checkpoint)
    success = fraction == 1
    metrics = dict(success=int(success), controller_level=level, controller_progress=progress,
                   ticks_to_level_2=300 if level == 2 else None, native_ticks=300,
                   delivered=delivered, upgraded=upgraded, objective_fraction=fraction,
                   assignment=number, order=goal if number else None, checkpoint=checkpoint,
                   round=turn, plan_sha256=digest)
    if layout["work"]:
        metrics["built"] = 0
    return dict(benchmark="screeps", seed=0, env_id=room, schema=instance["protocol"],
                instance_sha256=hashlib.sha256(exam.canonical(instance)).hexdigest(), max_steps=instance["max_steps"],
                initial_state_sha256=instance["initial_state_sha256"], finalized=True,
                terminated=level == 2, truncated=False, steps=300, elapsed_seconds=150,
                budget_exhausted=instance["max_steps"] == 300, invalid_actions=0, success=success, result_valid=True,
                reason="native_terminated" if level == 2 else "agent_finished",
                end_source="native" if level == 2 else "agent", sim_error=0,
                metrics=metrics, **{"return": int(success)})


def history(folder, final, change=None):
    room = final["env_id"]
    layout = ROOMS[room]
    m = final["metrics"]
    state = dict(ticks=0, room="W0N1", game_time=1, source_sha256=TEAM_SHA256,
                 controller_level=1, controller_progress=0, ticks_to_level_2=None, spawn_energy=300, creeps=[],
                 source_energy=layout["energy"], delivered=[0, 0], upgraded=[0, 0],
                 **{k: layout[k] for k in ("sources", "controller", "walls", "swamps")})
    if layout["work"]:
        state.update(site=layout["site"], required=layout["work"], built=0)
    assert hashlib.sha256(exam.canonical(state)).hexdigest() == final["initial_state_sha256"]
    with (folder / "room.jsonl").open("wb") as log, (folder / "episode.jsonl").open("wb") as episode:
        episode.write(exam.canonical(dict(event="start", instance_sha256=final["instance_sha256"])) + b"\n")
        for step in range(final["steps"] + 1):
            state.update(ticks=step, game_time=step + 1)
            if m["order"] and step >= m["order"]["issued_at"]:
                state.update(order=m["order"])
            if step == 299 and m["checkpoint"]:
                state.update(m["checkpoint"], checkpoint=m["checkpoint"])
            if step == final["steps"]:
                state.update({k: m[k] for k in ("controller_level", "controller_progress", "ticks_to_level_2",
                                                "delivered", "upgraded")})
            if change:
                change(state, step)
            log.write(exam.canonical(dict(state=state)) + b"\n")
            if step:
                episode.write(exam.canonical(dict(event="step", step=step,
                                                   state_sha256=hashlib.sha256(exam.canonical(state)).hexdigest())) + b"\n")
        episode.write(exam.canonical({"event": "final", **final}) + b"\n")


class ExamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_suite(exam.SUITE)
        cls.instances = {}
        cls.locks = {}
        for name in exam.PACKAGES:
            task = exam.tc.task_dir(name, exam.TASKS)
            cls.instances[name] = json.loads((task / "tests/instance.json").read_bytes())
            cls.locks[name] = {"agent": {"name": "local-test"},
                               "task": {"name": name, "digest": (task / "DIGEST").read_text().strip()}}

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

        self.plan = new_schedule()

    def report(self, jobs):
        return exam.score(jobs, self.plan)

    def job(self, label, names=(FIRST,), turn=1):
        chosen = exam.selection(self.plan, turn)
        if names is None:
            names = chosen
        job = self.root / label
        put(job / "lock.json", {"trials": [self.locks[name] for name in names]})
        for name in names:
            trial = job / name
            put(trial / "lock.json", self.locks[name])
            instance = self.instances[name]
            final = evidence(instance, turn, chosen[name], exam.commitment(self.plan))
            graded = exam.grade(final, instance, validate_metrics)
            put(trial / "artifacts/data/final.json", final)
            history(trial / "artifacts/data", final)
            put(trial / "verifier/metrics.json", graded)
            rewards = {k: v for k, v in graded.items() if isinstance(v, (int, float))}
            put(trial / "result.json", {"id": f"{label}/{name}", "task_name": name,
                                        "verifier_result": {"rewards": rewards}})
        return job

    def test_frozen_tasks(self):
        self.assertEqual(exam.PLAN["version"], "6.0.0")
        self.assertEqual(exam.ATTEMPTS, 3)
        self.assertEqual(exam.WEIGHTS, {"expand": 15, "coordinate": 35, "allocate": 50})
        self.assertEqual({v["env_id"] for v in self.instances.values()}, set(ROOMS))
        for name, instance in self.instances.items():
            task = exam.tc.task_dir(name, exam.TASKS)
            self.assertEqual(instance, exam.check_binding(self.locks[name]["task"]))
            self.assertEqual(instance, json.loads((task / "environment/sim/instance.json").read_bytes()))
            prompt = (task / "instruction.md").read_text(encoding="utf-8")
            self.assertIn(f"at most {instance['max_steps']} ticks", prompt)
            self.assertIn("900 seconds", prompt)
            self.assertEqual("harvest-shared" in prompt, instance["family"] == "allocate")
            for field, value in (("primary", "success"), ("success_label", "controller_reached_level_2")):
                wrong = deepcopy(instance)
                wrong["metric_spec"][field] = value
                with self.assertRaises(ValueError):
                    validate_instance(wrong)

    def test_partial_and_complete_totals(self):
        self.assertIsNone(self.report([])["score_100"])
        jobs = [self.job(str(i), None, i) for i in range(1, 4)]
        incomplete = self.report(jobs[:2])
        self.assertIsNone(incomplete["score_100"])
        self.assertEqual(incomplete["missing"], dict.fromkeys(exam.QUESTIONS, 1))
        result = self.report(jobs)
        self.assertEqual(result["graded"], 27)
        self.assertTrue(result["complete"])
        coordinate = [objective(room, 1, 100, targets(room, num)["deliveries"], [50, 50], number=num)
                      for room in ("S3-1", "S3-2", "C4")
                      for num in ((1, 2, 3) if room == "S3-1" else (0, 0, 0))]
        expected = 15 + 50 * .1875 + 35 * mean(coordinate)
        self.assertEqual(result["score_100"], round(expected, 1))
        self.assertEqual(len({d["room"] for d in result["trials"] if d["question"] == "D4"}), 3)
        self.assertEqual(result["questions"][FIRST]["scores_100"], [100] * 3)
        for group, points, wins in (("expand", 100, 1), ("coordinate", round(100 * mean(coordinate), 3), 0), ("allocate", 18.75, 0)):
            self.assertEqual(result["families"][group]["observed_mean_100"], points)
            self.assertEqual(result["families"][group]["success_rate"], wins)

    def test_void_and_unfinished_jobs_can_be_supplemented(self):
        broken = self.job("broken", None)
        result = broken / FIRST / "result.json"
        raw = json.loads(result.read_bytes())
        raw["verifier_result"]["rewards"]["infra_error"] = 1
        put(result, raw)
        unfinished = self.root / "unfinished"
        put(unfinished / "lock.json", {"trials": [self.locks[FIRST]]})
        jobs = [broken, unfinished, self.job("b", None, 2), self.job("c", None, 3)]
        self.assertEqual(self.report(jobs)["missing"], {FIRST: 1})
        jobs.append(self.job("replacement"))
        report = self.report(jobs)
        self.assertEqual(report["graded"], 27)
        self.assertEqual(len(report["excluded"]), 2)
        with self.assertRaisesRegex(ValueError, "valid attempts"):
            self.report(jobs + [self.job("fourth")])

    def test_constraints_and_ledger(self):
        self.assertAlmostEqual(objective("S3-1", 1, 199, [100, 50], [60, 139], number=1), .75 * .995)
        self.assertEqual(objective("S3-1", 2, 0, [100, 0], [100, 100], number=1), .1875)
        self.assertEqual(objective("A4", 2, 0, [50, 100], [120, 80], 50), .46875)
        self.assertEqual(objective("A4", 2, 0, [50, 100], [120, 80], 100), .75)
        snap = dict(ticks=299, delivered=[50, 100], upgraded=[70, 20], built=100)
        self.assertEqual(objective("A4", 2, 0, [50, 100], [120, 80], 100, checkpoint=snap), 1)
        instance = next(v for v in self.instances.values() if v["env_id"] == "A4")
        for change in ({"built": 101}, {"built": True}, {"upgraded": [199, 2]},
                       {"delivered": [2000, 0]}, {"success": 1}, {"controller_level": 3}):
            final = evidence(instance, 1, 0, exam.commitment(self.plan))
            final["metrics"].update(change)
            with self.assertRaises(ValueError):
                validate_metrics(final, instance)

    def test_schedule_and_isolation(self):
        self.assertEqual(len(exam.QUESTIONS), 9)
        self.assertEqual(len(exam.PACKAGES), 11)
        seen = []
        for turn in (1, 2, 3):
            selection = exam.selection(self.plan, turn)
            self.assertEqual(len(selection), 9)
            seen.extend(name for name in selection if name in exam.VARIANTS)
        self.assertCountEqual(seen, exam.VARIANTS)
        for key in ("layouts", "allocation", "transport"):
            broken = deepcopy(self.plan)
            broken[key][0] = broken[key][1]
            with self.assertRaises(ValueError):
                exam.commitment(broken)
        digest = exam.commitment(self.plan)
        for bad in (f"{digest}:1:D4-1:1", f"{digest}:1:S3-1:0", f"{digest}:4:S3-1:1", "bad"):
            with self.assertRaises(ValueError):
                assignment("S3-1", bad)
        for name, ins in self.instances.items():
            task = exam.tc.task_dir(name, exam.TASKS)
            compose = (task / "environment/docker-compose.yaml").read_text()
            main, sim = compose.split("\n  sim:\n")
            self.assertNotIn("SCREEPS_", main)
            self.assertIn("SCREEPS_" + ins["env_id"].replace("-", ""), sim)
            self.assertNotIn("screeps-files", (task / "environment/Dockerfile").read_text())
            self.assertFalse((task / "solution").exists())
            prompt = (task / "instruction.md").read_text(encoding="utf-8")
            if ins["env_id"] in ISSUE_TICK:
                self.assertIn(f"end of tick {ISSUE_TICK[ins['env_id']]}", prompt)
                for order in (1, 2, 3):
                    goal = targets(ins["env_id"], order)
                    a, b = goal["deliveries"]
                    x, y = goal["upgrades"]
                    self.assertIn(f"| {order} | {a} / {b} | {x} / {y} |", prompt)

    def test_wrong_schedule_or_duplicate_slot(self):
        name = "screeps-coordinate-i01-standard"
        job = self.job("first", [name])
        other = {**self.plan, "salt": "0" * 64}
        self.assertEqual(exam.score([job], other)["graded"], 0)
        with self.assertRaisesRegex(ValueError, "duplicate valid attempts"):
            self.report([job, self.job("second", [name])])

    def test_disclosure_and_checkpoint_are_bound_to_the_native_tick(self):
        choices = exam.selection(self.plan, 1)
        d4 = next(k for k in choices if k in exam.VARIANTS)
        job = self.job("stages", [d4])
        folder = job / d4 / "artifacts/data"
        final = json.loads((folder / "final.json").read_bytes())
        order = final["metrics"]["order"]
        for at, change in ((179, {"order": order}), (180, {"order": None}),
                           (181, {"order": {**order, "id": 9}}),
                           (299, {"upgraded": [0, 0]}), (300, {"checkpoint": None})):
            with self.subTest(tick=at):
                # Recompute hashes too. Internally consistent but mistimed records must fail.
                history(folder, final, lambda s, tick: s.update(change) if tick == at else None)
                self.assertEqual(self.report([job])["graded"], 0)
        history(folder, final)
        self.assertEqual(self.report([job])["graded"], 1)
        for path in ("episode.jsonl", "room.jsonl"):
            history(folder, final)
            (folder / path).write_bytes(b"")
            self.assertEqual(self.report([job])["graded"], 0)

    def test_checkpoint_boundary_and_mutually_exclusive_upgrades(self):
        for room in ISSUE_TICK:
            for number in (1, 2, 3):
                goal = targets(room, number)
                a, _ = goal["upgrades"]
                delivered = goal["deliveries"]
                work = ROOMS[room]["work"]
                snap = dict(ticks=299, delivered=delivered, upgraded=[40, 40], built=work) if work else None
                args = (room, 2, 0, delivered, [a, 200 - a], work)
                self.assertEqual(objective(*args, number=number, checkpoint=snap), 1)
                for other in {1, 2, 3} - {number}:
                    self.assertLessEqual(objective(*args, number=other, checkpoint=snap), .75)
                if work:
                    for change in (dict(ticks=300), dict(built=149), dict(upgraded=[0, 0]),
                                   dict(delivered=[74, 75])):
                        self.assertEqual(objective(*args, number=number, checkpoint={**snap, **change}), .75)

    def test_inconsistent_evidence_not_counted(self):
        name = next(k for k in exam.QUESTIONS if exam.QUESTIONS[k] == "coordinate")
        for i, part in enumerate(("final", "verifier", "reward", "missing")):
            job = self.job(str(i), [name])
            trial = job / name
            final = trial / "artifacts/data/final.json"
            if part == "final":
                data = json.loads(final.read_bytes())
                data["metrics"].update(controller_progress=3, upgraded=[1, 2], objective_fraction=.5)
                put(final, data)
            elif part == "verifier":
                path = trial / "verifier/metrics.json"
                data = json.loads(path.read_bytes())
                data["native_metrics"]["objective_fraction"] = .9
                put(path, data)
            elif part == "reward":
                path = trial / "result.json"
                data = json.loads(path.read_bytes())
                data["verifier_result"]["rewards"]["success"] = 1
                put(path, data)
            else:
                final.unlink()
            report = self.report([job])
            self.assertEqual(report["graded"], 0)
            self.assertEqual(report["excluded"][0]["reason"], "invalid_evidence")

    def test_timeout_keeps_the_earned_partial_score(self):
        name = next(k for k in exam.QUESTIONS if exam.QUESTIONS[k] == "coordinate")
        job = self.job("timed-out", [name])
        trial = job / name
        path = trial / "result.json"
        record = json.loads(path.read_bytes())
        record["exception_info"] = {"exception_type": "AgentTimeoutError"}
        put(path, record)
        path = trial / "artifacts/data/final.json"
        final = json.loads(path.read_bytes())
        final.update(reason="time_limit", end_source="budget")
        history(path.parent, final)
        put(path, final)
        put(trial / "verifier/metrics.json", exam.grade(final, self.instances[name], validate_metrics))
        result = self.report([job])
        self.assertEqual(result["questions"][name]["scores_100"], [round(100 * final["metrics"]["objective_fraction"], 3)])
        self.assertEqual(result["questions"][name]["success_rate"], 0)
        self.assertEqual(result["missing"][name], 2)

    def test_duplicate_and_stale_results_rejected(self):
        a, b = self.job("a"), self.job("b")
        with self.assertRaisesRegex(ValueError, "only be used once"):
            self.report([a, a])
        put(b / FIRST / "result.json", json.loads((a / FIRST / "result.json").read_bytes()))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.report([a, b])
        stale = deepcopy(self.locks[FIRST])
        stale["task"]["digest"] = "0" * 64
        put(a / "lock.json", {"trials": [stale]})
        with self.assertRaisesRegex(ValueError, "another edition"):
            self.report([a])


if __name__ == "__main__":
    unittest.main()
