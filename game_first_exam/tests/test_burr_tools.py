import json
from copy import deepcopy
from http.server import HTTPServer
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / f"game_first_exam/{part}") for part in ("benchmarks/burr-tools", "runtime")]
sys.path.insert(0, str(ROOT / "shared/connection"))

from adapter import Adapter  # noqa: E402
from burr_tools_client import GameClient  # noqa: E402
import instance_schema  # noqa: E402
from config_schema import register_instance_schema  # noqa: E402
from grade import grade  # noqa: E402
from metric_rules import validate_metrics  # noqa: E402
from server import Game, InvalidAction  # noqa: E402
from turning_server import TurningGame, TurningHandler  # noqa: E402


def voxels(state, ids):
    return {tuple(a + b for a, b in zip(cell, state["origins"][i]))
            for i in ids for cell in state["voxels"][i]}


def clear(state, action):
    """Independent sweep check over the public cubes, not the native movement cache."""
    op, ids, direction, *distance = action.split()
    moving = set(map(int, ids.split(",")))
    group = next(g for g in state["groups"] if moving < set(g))
    stationary = voxels(state, set(group) - moving)
    selected = voxels(state, moving)
    axis = "XYZ".index(direction[1])
    sign = 1 if direction[0] == "+" else -1
    limit = int(distance[0]) if op == "slide" else float("inf")
    for a in selected:
        for b in stationary:
            if 0 < sign * (b[axis] - a[axis]) <= limit and all(a[i] == b[i] for i in range(3) if i != axis):
                return False
    return True


class BurrToolsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)

    def test_native_references_and_sealed_scores(self):
        for family, (_, count) in instance_schema.PUZZLES.items():
            with self.subTest(family=family), TemporaryDirectory() as tmp:
                task = ROOT / f"game_first_exam/tasks/burr-tools/burr-tools-{family}-i01-standard"
                instance = json.loads((task / "tests/instance.json").read_text())
                adapter = Adapter(instance, None)
                self.addCleanup(adapter.close)
                opening = adapter.observe()
                self.assertEqual(len(voxels(opening, range(count))), sum(map(len, opening["voxels"])))
                with patch("server.Recorder") as recorder:
                    game = Game(adapter, instance, tmp)
                    self.assertIsNone(game.final)
                    frame = recorder.return_value.frame.call_args.args[0]
                    self.assertEqual(frame.shape, (480, 800, 3))
                    self.assertGreater(frame.std(), 10)
                    self.assertEqual(adapter.observe(), opening)
                    self.assertEqual(adapter.metrics()["separation_score"], 0)
                    self.assertEqual("path_check" in game.spec(), family == "turning-disassembly")

                    def submit(action):
                        return game.submit({"action": action, "expected_step": game.steps, "request_id": str(game.steps)})

                    with self.assertRaises(InvalidAction):
                        submit("slide 0 +X 0")
                    self.assertEqual(game.steps, 0)
                    self.assertEqual(submit("slide 0,0 +X 1")["observation"]["last_action"], "invalid_group")
                    blocked = next(f"split {i} {d}{a}" for i in range(count) for d in "+-" for a in "XYZ"
                                   if not clear(opening, f"split {i} {d}{a}"))
                    self.assertEqual(submit(blocked)["observation"]["last_action"], "blocked")
                    self.assertEqual(adapter.origins, opening["origins"])

                    if family == "turning-disassembly":
                        self.assertEqual(submit("turn 1 +X 0 1")["observation"]["last_action"], "invalid_turn")
                        self.assertEqual(submit("turn 1 +X 0 0")["observation"]["last_action"], "blocked")
                    rejected = game.steps
                    references = (task / "solution/actions.txt").read_text().splitlines()
                    groups = 1
                    for action in references:
                        before = adapter.observe()
                        translation = action.startswith(("slide ", "split "))
                        if translation:
                            self.assertTrue(clear(before, action), action)
                        else:
                            fingerprint = adapter.fingerprint()
                            self.assertEqual(adapter.check_turn(action), {"status": "clear", "turn_feedback": None})
                            self.assertEqual(adapter.fingerprint(), fingerprint)
                        obs = submit(action)
                        self.assertEqual(obs["observation"]["last_action"], "moved", action)
                        groups += action.startswith("split ")
                        self.assertEqual(len(adapter.groups), groups)
                        if not translation:
                            for group in adapter.groups:
                                self.assertEqual(len(voxels(adapter.observe(), group)),
                                                 sum(len(opening["voxels"][i]) for i in group))
                        if groups == 2:
                            self.assertEqual(adapter.metrics()["separation_score"], round(100 / (count - 1), 6))
                    self.assertTrue(obs["done"])
                    graded = grade(game.final, instance, validate_metrics)
                    self.assertEqual(graded["primary_score"], 100)
                    self.assertEqual(graded["steps"], len(references) + rejected)
                    self.assertEqual(graded["return"], count - 1)
                    self.assertEqual(graded["reason"], "native_terminated")
                    self.assertGreater(recorder.return_value.frame.call_args.args[0].std(), 10)
                    tampered = deepcopy(game.final)
                    tampered["metrics"]["groups"][0] = tampered["metrics"]["groups"][1][:]
                    with self.assertRaisesRegex(ValueError, "invalid BurrTools partition"):
                        grade(tampered, instance, validate_metrics)
                    tampered = deepcopy(game.final)
                    tampered["metrics"]["separation_score"] = 50
                    with self.assertRaisesRegex(ValueError, "inconsistent BurrTools score"):
                        grade(tampered, instance, validate_metrics)

    def test_path_checks_over_http(self):
        task = ROOT / "game_first_exam/tasks/burr-tools/burr-tools-turning-disassembly-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with TemporaryDirectory() as tmp, patch("server.Recorder") as recorder, HTTPServer(
            ("127.0.0.1", 0), TurningHandler
        ) as http:
            game = http.game = TurningGame.open(Adapter, instance, None, tmp)
            self.addCleanup(game.adapter.close)
            thread = Thread(target=http.serve_forever)
            thread.start()
            try:
                client = GameClient(f"http://127.0.0.1:{http.server_port}")
                self.assertEqual(client.spec()["path_check"]["max_checks"], 2000)
                game._spec["path_check"]["max_checks"] = 3
                opening = client.observe()["observation"]
                with self.assertRaisesRegex(ValueError, "stale expected_step"):
                    client.check("turn 0 +X 0 0", expected_step=1)
                with self.assertRaisesRegex(ValueError, "only accept"):
                    client.check("slide 0 +Y 1", expected_step=0)

                sweep = "turn 0 +Z -12 2"
                probe = client.check(sweep, expected_step=0, request_id="first")
                self.assertEqual(probe, client.check(sweep, expected_step=0, request_id="first"))
                self.assertEqual(probe["checks_remaining"], 2)
                self.assertEqual(probe["status"], "blocked")
                hit = probe["turn_feedback"]
                self.assertEqual((hit["kind"], hit["segment"], hit["moving_piece"]), ("path_collision", 0, 0))
                self.assertIn(hit["blocking_piece"], (1, 2))
                self.assertLess(0, hit["angle_deg"])
                self.assertLess(hit["angle_deg"], 90)

                endpoint = client.check("turn 0 +X 0 0 0,2,0", expected_step=0)
                self.assertEqual(endpoint["turn_feedback"]["kind"], "end_overlap")
                self.assertEqual(endpoint["turn_feedback"]["segment_fraction"], 1)
                invalid = client.check("turn 0 +X 0 1", expected_step=0)
                self.assertEqual((invalid["status"], invalid["checks_remaining"]), ("invalid_turn", 0))
                with self.assertRaisesRegex(ValueError, "budget exhausted"):
                    client.check(sweep, expected_step=0)
                self.assertEqual(client.observe()["observation"], opening)
                self.assertEqual(client.observe()["steps_remaining"], 400)
                self.assertEqual(recorder.return_value.frame.call_count, 1)
                self.assertEqual(sum(call.args[0]["event"] == "path_check"
                                     for call in recorder.return_value.event.call_args_list), 3)

                live = client.step(sweep, expected_step=0)
                self.assertEqual(live["observation"]["last_action"], "blocked")
                self.assertEqual(live["observation"]["turn_feedback"], hit)
                self.assertEqual(live["observation"]["origins"], opening["origins"])
                self.assertEqual(live["steps_remaining"], 399)
                self.assertNotIn("turn_feedback", client.step("slide 0 +Y 1", expected_step=1)["observation"])
                game.finalize("agent_finished")
                with self.assertRaisesRegex(ValueError, "episode closed"):
                    client.check(sweep, expected_step=2)
            finally:
                http.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
