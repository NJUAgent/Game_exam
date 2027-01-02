"""FLE adapter boundaries and a known trajectory scored by the pinned authors' code."""
import json
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
import sys
import tempfile
import time
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

TASK = Path(__file__).resolve().parents[1] / "benchmarks/factorio"
sys.path[:0] = [str(TASK), str(TASK.parents[1] / "runtime")]
from adapter import Episode, Handler, ObservationUnavailable, native, opening_fingerprint
from metric_rules import grade, validate


class FactorioTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "episode.json"
        self.reply = {"reward": 2, "production_score": 8, "automated_production_score": 4,
                      "terminated": False, "truncated": False, "error_occurred": False,
                      "windows": [{"ticks": 3600, "dynamic": {"steel-plate": n}} for n in (2, 1)],
                      "game_state_raw": "private upstream snapshot", "result": "observed"}
        self.bridge = Mock(side_effect=lambda cmd, payload=None:
                           {"reset": {}, "observe": {"entities": [], "inventory": [], "character_positions": []},
                            "system-prompt": {"system_prompt": "api"},
                            "execute": self.reply}[cmd])
        self.session = Episode(self.bridge, self.output, task_key="steel_plate_throughput", action_limit=64)

    def test_retry_only_safe_native_reads(self):
        with patch("adapter.time.sleep"), patch("adapter.request", side_effect=[ConnectionError(), {"ok": 1}]) as call:
            self.assertEqual(native("observe"), {"ok": 1})
            self.assertEqual(call.call_count, 2)
        with patch("adapter.time.sleep"), patch("adapter.request", side_effect=TimeoutError()) as call:
            with self.assertRaises(ObservationUnavailable):
                native("observe")
            self.assertEqual(call.call_count, 3)
            with self.assertRaises(RuntimeError):
                native("execute", {"code": "print(1)"})
            self.assertEqual(call.call_count, 4)

    def test_observe_outage_preserves_playable_episode(self):
        self.session.execute(1, "print(1)")
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.episode = self.session
            self.bridge.side_effect = ObservationUnavailable("temporary")
            thread = Thread(target=server.handle_request, daemon=True)
            thread.start()
            conn = HTTPConnection(*server.server_address, timeout=5)
            try:
                conn.request("GET", "/observe")
                response = conn.getresponse()
                self.assertEqual(response.status, 503)
                self.assertTrue(json.load(response)["retryable"])
            finally:
                conn.close()
                thread.join()
        self.assertIsNone(self.session.fault)
        self.bridge.side_effect = lambda *_: self.reply
        self.assertEqual(self.session.execute(2, "print(2)")["step"], 2)

    def test_repl_timeout_cannot_leave_an_action_running(self):
        from factorio_rcon import RCONClient
        from fle.env import FactorioInstance
        from window_probe import install_deadline

        changes = []

        def evaluate(source):
            if source == "slow":
                time.sleep(.08)
            changes.append(source)
            return source

        with patch.object(FactorioInstance, "eval_with_error", FactorioInstance.eval_with_error), \
                patch.object(RCONClient, "send_commands", RCONClient.send_commands):
            install_deadline()
            instance = SimpleNamespace(namespaces=[SimpleNamespace(eval_with_timeout=evaluate)])
            with self.assertRaises(TimeoutError):
                FactorioInstance.eval_with_error(instance, "slow", timeout=.02)
            self.assertEqual(FactorioInstance.eval_with_error(instance, "next", timeout=1), "next")
            time.sleep(.1)
            self.assertEqual(changes, ["next"])

    def test_all_native_recipes_and_holdouts(self):
        from fle.eval.tasks import TaskFactory
        from instance_schema import PROFILES_BY_TASK
        for key, (_, item, _) in PROFILES_BY_TASK.items():
            task = TaskFactory.create_task(key)
            self.assertEqual((task.trajectory_length, task.quota, task.throughput_entity, task.holdout_wait_period),
                             (64, 16, item, 60))

    def test_retry_is_one_native_action(self):
        result = self.session.execute(1, "print(1)")
        self.assertEqual(result, self.session.execute(1, "print(1)"))
        self.assertNotIn("game_state_raw", result)
        with self.assertRaises(ValueError):
            self.session.execute(1, "print(2)")
        self.assertEqual([call.args for call in self.bridge.call_args_list if call.args[0] == "execute"],
                         [("execute", {"agent_idx": 0, "code": "print(1)"})])
        for route in ("/reset", "/game-state", "/execute", "/seal"):
            with self.assertRaises(ValueError):
                self.session.dispatch("POST", route, {})
        self.assertFalse(self.session.sealed)

    def test_native_end_and_budget(self):
        for i in range(1, 65):
            self.session.execute(i, "print(1)")
        with self.assertRaises(ValueError):
            self.session.execute(65, "print(1)")
        self.assertFalse(self.session.steps[-1]["terminated"])

    def test_public_client_and_source_boundary_preserve_step_count(self):
        self.assertEqual(self.session.dispatch("GET", "/spec", {})["max_steps"], 64)
        self.assertEqual(self.session.dispatch("GET", "/observe", {})["step"], 0)
        with self.assertRaisesRegex(ValueError, "Import belongs"):
            self.session.dispatch("POST", "/submit", {"expected_step": 0, "action": "import math"})
        action = {"expected_step": 0, "action": "stock = inspect_inventory()\nprint(stock)"}
        self.assertEqual(self.session.dispatch("POST", "/submit", action)["step"], 1)
        self.assertEqual(self.session.dispatch("POST", "/submit", action)["step"], 1)
        self.assertEqual(sum(call.args[0] == "execute" for call in self.bridge.call_args_list), 1)

    def test_native_recipe_name_can_be_used_but_not_overwritten(self):
        for action in ("RecipeName = 1", "RecipeName.BasicOilProcessing = 1",
                       "print(RecipeName._member_map_)", "RecipeName.BasicOilProcessing()"):
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.session.dispatch("POST", "/submit", {"expected_step": 0, "action": action})
        self.assertEqual(self.session.status()["step"], 0)
        self.assertFalse(any(call.args[0] == "execute" for call in self.bridge.call_args_list))

        source = ("ref = get_entity(Prototype.OilRefinery, Position(x=1, y=1))\n"
                  "set_entity_recipe(ref, RecipeName.BasicOilProcessing)")
        reply = self.session.dispatch("POST", "/submit", {"expected_step": 0, "action": source})
        self.assertEqual(reply["step"], 1)
        self.bridge.assert_called_with("execute", {"agent_idx": 0, "code": source})

    def test_native_goal_allows_more_actions(self):
        self.reply.update(terminated=True, reward=16)
        self.reply["windows"][0]["dynamic"]["steel-plate"] = 16
        reply = self.session.execute(1, "sleep(60)")
        self.assertEqual(reply["next_step"], 2)
        self.assertTrue(reply["native_goal"])
        self.assertFalse(reply["done"] or reply["terminated"])
        self.assertEqual(self.session.execute(2, "sleep(60)")["step"], 2)

    def test_frozen_opening_ignores_ticks_and_rejects_another_inventory(self):
        start = {"entities": [], "character_positions": [], "inventory": [{"type": "coal", "quantity": 1}]}
        expected = opening_fingerprint(start)
        self.assertEqual(opening_fingerprint({**start, "game_info": {"tick": 12}}), expected)
        other = opening_fingerprint({**start, "inventory": []})
        evidence = {"task": "steel_plate_throughput", "sealed": True, "fault": None,
                    "initial_state_sha256": other, "steps": []}
        task = SimpleNamespace(task_key=evidence["task"], trajectory_length=64)
        with self.assertRaisesRegex(ValueError, "frozen instance"):
            validate(evidence, task, expected)
        self.assertEqual(validate(evidence, task, other), [])

    def test_failed_native_step_cannot_be_retried_or_graded(self):
        self.bridge.side_effect = RuntimeError("native connection lost")
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.episode = self.session
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for command, payload in (("step", {"number": 1, "code": "sleep(1)"}),
                                         ("step", {"number": 1, "code": "sleep(1)"}), ("seal", {})):
                    conn = HTTPConnection(*server.server_address, timeout=5)
                    try:
                        conn.request("POST", "/" + command, json.dumps(payload))
                        response = conn.getresponse()
                        self.assertEqual(response.status, 503)
                        self.assertIn("native connection lost", json.load(response)["error"])
                    finally:
                        conn.close()
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual(sum(call.args[0] == "execute" for call in self.bridge.call_args_list), 1)
        saved = json.loads(self.output.read_text())
        self.assertIsNotNone(saved["fault"])
        self.assertFalse(saved["sealed"])
        with self.assertRaises(RuntimeError):
            self.session.seal()

    def test_native_scorer_and_target_are_distinct(self):
        from fle.eval.tasks.task_definitions.lab_play.throughput_tasks import steel_plate_throughput

        self.session.execute(1, "print(1)")
        with self.assertRaises(ValueError):
            validate(json.loads(self.output.read_text()), steel_plate_throughput, self.session.initial_state_sha256)
        flow = {"steel-plate": 0, "iron-ore": 0, "iron-plate": 0}
        self.session.factory_test = {"start": 0, "buildings": 2, "windows": [
            {"tick": 3600 * n, "intact": flow, "empty": flow} for n in range(1, 9)]}
        self.session.seal()
        with self.assertRaises(ValueError):
            self.session.execute(2, "print(2)")
        episode = json.loads(self.output.read_text())
        result = grade(episode, self.root, "steel_plate_throughput", self.session.initial_state_sha256)
        self.assertEqual(result,
                         {"fle_inspect_score": 0.5, "steel_plate_goal_reached": 0,
                          "peak_automatic_units": 2, "peak_points": 1.25, "intact_points": 0,
                          "automatic_points": 0, "exam_score": 1.25})
        episode["fault"] = "bridge disconnected"
        with self.assertRaises(ValueError):
            validate(episode, steel_plate_throughput, self.session.initial_state_sha256)


if __name__ == "__main__":
    unittest.main()
