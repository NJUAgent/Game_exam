"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/flatland"
sys.path[:0] = [str(EXAM / "benchmarks/flatland"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "flatland-commuter-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def play(task, script, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = GameClient(f"http://127.0.0.1:{server.server_port}", startup_timeout=3)
            with patch("game_client.GameClient", return_value=client):
                runpy.run_path(str(script), run_name="__main__")
        finally:
            server.shutdown()
            worker.join()
            game.close()
    return json.loads((output / "final.json").read_text())


class NativeTests(unittest.TestCase):
    def test_service_rules(self):
        from service_rules import Schedule, met

        spec = {"train_count": 2, "arrival_windows": [[3, 4], [4, 5]],
                "station_calls": [[0, 8, 2, 1, 2, 2]], "closures": [[8, 3, 2, 2]],
                "arrival_gaps": [[0, 1, 1, 1]]}
        stopped = {"state": "STOPPED", "position": [8, 2, 1]}
        moving = {"state": "MOVING", "position": [8, 2, 1]}
        other = {"state": "MOVING", "position": [8, 4, 1]}
        blocked = {"state": "MOVING", "position": [8, 3, 1]}
        done = {"state": "DONE", "position": None}

        def dispatch(first=stopped, second=other):
            schedule = Schedule(spec)
            schedule.update(1, [first, other])
            schedule.update(2, [stopped, second])
            schedule.update(3, [done, other])
            schedule.update(4, [done, done])
            return schedule.evidence()

        evidence = dispatch()
        self.assertTrue(met(spec, evidence))
        self.assertFalse(met(spec, dispatch(first=moving)))
        self.assertFalse(met(spec, dispatch(second=blocked)))
        self.assertFalse(met(spec, dict(evidence, arrival_ticks=[3, 5])))
        self.assertFalse(met(spec, dict(evidence, arrival_ticks=[2, 3])))

    def test_delay_budget(self):
        from service_rules import efficiency, met

        contract = dict(train_count=3, due_ticks=[3, 5, 6], max_total_delay=3,
                        arrival_windows=[[1, 10]] * 3, station_calls=[], arrival_gaps=[])
        evidence = dict(arrival_ticks=[1, 6, 8], longest_stops=[], first_closure_violation=None)
        self.assertTrue(met(contract, evidence))
        self.assertEqual(efficiency(contract, evidence),
                         dict(total_delay=3, on_time_rate=1/3, completion_rate=1.0))
        self.assertFalse(met(contract, dict(evidence, arrival_ticks=[1, 6, 9])))
        self.assertFalse(met(contract, dict(evidence, arrival_ticks=[1, None, 6])))

    def test_breakdowns(self):
        task = TASKS / "flatland-recovery-i01-standard"
        game = Adapter(load(task))
        self.addCleanup(game.close)
        seen = False
        for command in json.loads((task / "solution/route.json").read_text()):
            game.step(command)
            seen |= any(t["remaining_repair_ticks"] > 0 for t in game.observe()["trains"])
        self.assertTrue(seen)
        self.assertTrue(game.success())

    def test_timetable_missed_obligations(self):
        """All trains arrive. One change to a reference dispatch must still cost the point."""
        from service_rules import CONTRACTS

        for family, train, tick, expected in [
            ("platform-order", 0, 92, "station"),
            ("counterflow", 8, 41, "closure"),
            ("arrival-pulse", 0, 100, "gap"),
        ]:
            with self.subTest(family=family), tempfile.TemporaryDirectory() as directory:
                task = TASKS / f"flatland-{family}-i01-standard"
                rules = CONTRACTS[family]
                actions = json.loads((task / "solution/route.json").read_text())
                own = [cmd[train] for cmd in actions]
                index = tick - 1
                if family == "platform-order":
                    self.assertEqual(own[index], "4")
                    own[index], own[index + 1] = own[index + 1], own[index]
                else:
                    self.assertEqual(own[-1], "0")
                    own.insert(index, "4")
                    own.pop()
                actions = [cmd[:train] + key + cmd[train + 1:] for cmd, key in zip(actions, own)]
                folder = Path(directory)
                (folder / "route.json").write_text(json.dumps(actions))
                (folder / "solve.py").write_text((task / "solution/solve.py").read_text())
                final = play(task, folder / "solve.py", folder / "live")
                result = grade(final, load(task), validate_metrics)
                self.assertTrue(result["result_valid"])
                self.assertEqual(result["primary_score"], 0)
                m = final["metrics"]
                self.assertTrue(all(m["arrivals"]))
                arrivals = m["arrival_ticks"]
                self.assertTrue(all(lo <= t <= hi for t, (lo, hi) in zip(arrivals, rules["arrival_windows"])))
                self.assertEqual(m["first_closure_violation"] is not None, expected == "closure")
                self.assertEqual(any(t < c[-1] for t, c in zip(m["longest_stops"], rules["station_calls"])),
                                 expected == "station")
                self.assertEqual(any(not lo <= arrivals[j] - arrivals[i] <= hi
                                     for i, j, lo, hi in rules["arrival_gaps"]), expected == "gap")

    def test_opening(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        game.spec()
        game.observe()
        self.assertEqual(game.frame().shape[2], 3)
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        config["seed"] += 1
        with self.assertRaises(ValueError):
            validate_instance(config)

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 20)
        cases.append((CONTROL, EXAM / "tests/benchmarks/flatland/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                if "total_delay" in final["metrics"]:
                    final["metrics"]["total_delay"] += 1
                    with self.assertRaises(ValueError):
                        grade(final, load(task), validate_metrics)
                    final["metrics"]["total_delay"] -= 1
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
