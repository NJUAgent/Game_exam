from collections import Counter
from contextlib import closing
from http.client import HTTPMessage
from io import BytesIO
import json
import queue
from pathlib import Path
import tempfile
import tomllib
import unittest

import isolated
import schedule
import series
from kit import baseline_protocol


class BotRepliesTests(unittest.TestCase):
    def test_wall_guard_uses_arrival_time_for_both_seats(self):
        replies = isolated.BotReplies()
        replies.put((9.95, 10.0, b"1 S S S"))
        replies.put((10.05, 10.1, b"1 S S S"))
        replies.deadline = 10.0
        self.assertEqual(replies.get_nowait(), (10.0, b"1 S S S"))
        with self.assertRaises(queue.Empty):
            replies.get_nowait()
        replies.put((10.1, 10.1, None))
        self.assertEqual(replies.get_nowait(), (10.1, None))


class BaselineProtocolTests(unittest.TestCase):
    def test_only_practice_seed_style_and_seat_are_accepted(self):
        request = {"seed": 8, "style": "auto", "seat": 1}
        raw = baseline_protocol.encode(request)
        headers = HTTPMessage()
        headers["Content-Length"] = str(len(raw))
        body = baseline_protocol.read_body(BytesIO(raw), headers, 128)
        self.assertEqual(baseline_protocol.start_fields(body), (8, "auto", 1))
        for invalid in ({**request, "seed": 1 << 32}, {**request, "seat": True},
                        {**request, "style": "unknown"}, {**request, "metadata": "extra"}):
            with self.subTest(request=invalid), self.assertRaises(ValueError):
                baseline_protocol.start_fields(invalid)

    def test_frame_size_and_shape(self):
        for raw, sizes in ((b"[]", [2]), (b"{}", []), (b"{}", [2, 2]), (b"{}", [4]),
                           (b"{}", [-1]), (b'{"seed":123456789}', [18])):
            headers = HTTPMessage()
            for size in sizes:
                headers["Content-Length"] = str(size)
            with self.subTest(frame=raw, sizes=sizes), self.assertRaises(ValueError):
                baseline_protocol.read_body(BytesIO(raw), headers, 12)
        headers = HTTPMessage()
        headers["Content-Length"] = "2"
        headers["Transfer-Encoding"] = "chunked"
        with self.assertRaises(ValueError):
            baseline_protocol.read_body(BytesIO(b"{}"), headers, 12)


class StagedTaskTests(unittest.TestCase):
    def test_restricted_task(self):
        import game_network
        with tempfile.TemporaryDirectory() as tmp:
            task = game_network.stage(series.TASK, Path(tmp), "restricted")
            config = tomllib.loads((task / "task.toml").read_text())
            game_network.validate(task, config)
            self.assertEqual(config["agent"]["allowed_hosts"], ["sim"])
            self.assertEqual(config["verifier"]["network_mode"], "no-network")
            self.assertEqual(config["metadata"]["agent_instructions"]["by_type"], {"coding": "instruction.md"})
            dev = (task / "environment/Dockerfile").read_text()
            self.assertNotIn("baseline.cpp", dev)
            self.assertNotIn("baseline_service.py", dev)
            self.assertIn("baseline.cpp", (task / "environment/sim/Dockerfile").read_text())

    def test_failed_oracle_is_not_a_successful_smoke_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            path = job / "trial/result.json"
            path.parent.mkdir()
            self.assertFalse(series.oracle_completed(job))
            rewards = {"success": 1, "graded_by_submission": 1, "infra_error": 0}
            record = {"exception_info": None, "verifier_result": {"rewards": rewards}}
            series.dump(path, record)
            self.assertTrue(series.oracle_completed(job))
            series.dump(path, {**record, "exception_info": {"exception_type": "NonZeroAgentExitCodeError"}})
            self.assertFalse(series.oracle_completed(job))
            rewards["success"] = 0
            series.dump(path, record)
            self.assertFalse(series.oracle_completed(job))

    def test_only_verified_bytes_enter_the_series(self):
        with tempfile.TemporaryDirectory() as tmp:
            trial = Path(tmp)
            source = trial / "artifacts/app/output/bot.cpp"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"cpp")
            target = trial / "A.cpp"
            path = trial / "verifier/final.json"
            path.parent.mkdir()
            instance = series.read(series.TASK / "tests/instance.json")
            final = {"benchmark": "meowtank", "result_valid": True, "error_category": None,
                     "success": True, "metrics": {"buildable": 1, "submission_valid": True},
                     "instance_sha256": series.digest(json.dumps(instance, sort_keys=True, separators=(",", ":")).encode()),
                     "submission_sha256": {"bot.cpp": series.digest(b"cpp")}}
            series.dump(path, final)
            rewards = dict(primary_score=1, graded_by_submission=1, infra_error=0,
                           resource_monitor_missing=0, resource_enforced=1)
            for field in ("resource_monitor_missing", "infra_error", "resource_enforced", "primary_score"):
                with self.subTest(field=field), self.assertRaises(isolated.InfrastructureError):
                    series.verified_source(trial, {**rewards, field: 1 - rewards[field]}, target)
            self.assertEqual(series.verified_source(trial, rewards, target)["status"], "sealed")
            source.write_bytes(b"changed")
            with self.assertRaises(isolated.InfrastructureError):
                series.verified_source(trial, rewards, target)
            final.update(success=False, metrics={"buildable": 0, "submission_valid": False})
            series.dump(path, final)
            status = series.verified_source(trial, {**rewards, "primary_score": 0}, trial / "B.cpp")
            self.assertEqual(status["status"], "invalid")
            self.assertFalse((trial / "B.cpp").exists())


class ScheduleTests(unittest.TestCase):
    def test_private_commitment_and_paired_seats(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "fixture"
            proof = schedule.prepare(run)
            sealed = schedule.load(run)
            self.assertEqual(schedule.commitment(sealed), proof)
            games = list(schedule.games(sealed))
            self.assertEqual(len(games), 30)
            self.assertEqual(Counter(x["a_seat"] for x in games), {0: 15, 1: 15})
            self.assertEqual(Counter(x["style"] for x in games),
                             {"open": 8, "brick": 8, "water": 8, "steel": 6})
            self.assertEqual(len({game["seed"] for game in games}), 15)
            for first, second in zip(games[::2], games[1::2]):
                self.assertEqual((first["seed"], first["style"]), (second["seed"], second["style"]))
                self.assertNotEqual(first["a_seat"], second["a_seat"])
                self.assertGreaterEqual(first["seed"], schedule.OFFICIAL_START)
            self.assertEqual(run.stat().st_mode & 0o777, 0o700)

    def test_reject_practice_seed_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "fixture"
            schedule.prepare(run)
            sealed = schedule.load(run)
            row = sealed["maps"][0]
            row["first_a_seat"] ^= 1
            (run / "private-schedule.json").write_text(json.dumps(sealed))
            with self.assertRaisesRegex(ValueError, "commitment"):
                schedule.load(run)
            for seed in (8, 100, 200, schedule.PRACTICE_STOP - 1, schedule.OFFICIAL_STOP):
                row["seed"] = seed
                with self.assertRaisesRegex(ValueError, "reserved namespace"):
                    schedule.validate(sealed)


class GradingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_dir = Path(cls.enterClassContext(tempfile.TemporaryDirectory())) / "run"
        proof = schedule.prepare(cls.run_dir)
        cls.games = list(schedule.games(schedule.load(cls.run_dir)))
        official = cls.run_dir / "official"
        cls.replays = official / "games"
        cls.replays.mkdir(parents=True)
        series.dump(official / "provenance.json", {"schedule_sha256": proof})
        cls.rows = []
        with series._grading_referee() as engine:
            for index, game in enumerate(cls.games):
                seat = game["a_seat"]
                names = ["A", "B"] if seat == 0 else ["B", "A"]
                style = schedule.STYLES.index(game["style"])
                # Exercise a native 300-turn draw, a simultaneous exit and both single exits.
                if index == 0:
                    dead = []
                elif index == 1:
                    dead = [0, 1]
                else:
                    dead = [seat ^ (index % 2)]
                faults = [{"seat": i, "turn": 1, "kind": "exit"} for i in dead]
                with closing(engine.Game(2, game["seed"], style=style)) as judge:
                    orders = []
                    if dead:
                        judge.forfeit(dead)
                    else:
                        while not judge.done:
                            orders.append(judge.step(None)["orders"])
                    result = dict(judge.result(), sig=judge.signature(), n_faults=len(faults),
                                  seed=game["seed"], names=names,
                                  bots=[{"dead": "exit" if i in dead else None} for i in range(2)])
                    replay = dict(judge.header(), result=result, names=names, mode="formal",
                                  faults=faults, orders=orders)
                series.dump(cls.replays / f"{game['id']}.json", replay)
                cls.rows.append(dict(game, points_a=result["score"][seat], points_b=result["score"][1 - seat],
                                     reason=result["reason"], turns=result["turns"],
                                     signature=result["sig"], faults=len(faults), attempt=1))

    def test_complete_swapped_series_and_partial_series(self):
        rows = [{k: str(v) for k, v in row.items()} for row in reversed(self.rows)]
        report = series.summary(rows, self.run_dir)
        self.assertEqual(report["winner"], "draw")
        self.assertEqual(report["scores"]["A"], {"wins": 14, "draws": 2, "losses": 14, "points": 15})
        partial = series.summary(self.rows[:-1], self.run_dir)
        self.assertEqual((partial["status"], partial["games_played"], partial["winner"]),
                         ("incomplete", 29, None))

    def test_cannot_grade_by_count_or_points_alone(self):
        with self.assertRaisesRegex(ValueError, "committed run"):
            series.summary(self.rows)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            series.summary([self.rows[1], *self.rows[1:]], self.run_dir)
        first = self.rows[0]
        for key, value in (("id", "unknown"), ("seed", first["seed"] + 1), ("style", "other"),
                           ("map", 2), ("a_seat", 1 - first["a_seat"])):
            with self.subTest(field=key), self.assertRaises(ValueError):
                series.summary([dict(first, **{key: value}), *self.rows[1:]], self.run_dir)

    def test_conflicting_and_complementary_score_edits(self):
        loss = self.rows[2]
        self.assertEqual((loss["points_a"], loss["points_b"]), (0, 1))
        for points_b in (1, 0):
            edited = dict(loss, points_a=1, points_b=points_b)
            with self.subTest(points_b=points_b), self.assertRaisesRegex(ValueError, "points_a"):
                series.summary([edited, *self.rows[:2], *self.rows[3:]], self.run_dir)

    def test_mismatched_commitment_cannot_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "other"
            schedule.prepare(run)
            (run / "official").mkdir()
            proof = schedule.commitment(schedule.load(self.run_dir))
            series.dump(run / "official/provenance.json", {"schedule_sha256": proof})
            with self.assertRaisesRegex(ValueError, "commitment"):
                series.summary(self.rows, run)

    def test_replay_claims_must_match_native_outcome(self):
        with series._grading_referee() as engine:
            for index in (0, 2):
                game = self.games[index]
                path = self.replays / f"{game['id']}.json"
                for field, value in (("winner", game["a_seat"]), ("score", [1, 1]),
                                     ("final", "changed"), ("sig", "changed"), ("names", ["A", "A"])):
                    replay = series.read(path)
                    replay["result"][field] = value
                    with self.subTest(game=index, field=field), self.assertRaisesRegex(ValueError, field):
                        series._replay_score(engine, game, replay)
                replay = series.read(path)
                if index == 0:
                    replay["orders"].pop()
                else:
                    replay["faults"].clear()
                with self.assertRaises(ValueError):
                    series._replay_score(engine, game, replay)


if __name__ == "__main__":
    unittest.main()
