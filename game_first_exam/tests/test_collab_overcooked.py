"""Offline checks for the two Codex seats, their shared clock and sealed evidence."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

EXAM = Path(__file__).resolve().parents[1]
KITCHEN = EXAM / "benchmarks/collab_overcooked"
sys.path.insert(0, str(KITCHEN))
from game_client import GameClient
from native_grade import episode_status
from role_channel import KitchenCutoff, KitchenProgress, ROLE_CAPS, RoleChannel


class KitchenTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.progress = KitchenProgress(30)
        self.progress.collect = self.root / "collect"

    def seat(self, name):
        directory = self.root / name
        directory.mkdir()
        channel = RoleChannel(name, directory, self.progress)
        channel.finished = directory / "finished"
        self.addCleanup(channel.server.server_close)
        self.addCleanup(channel.server.shutdown)
        self.addCleanup(channel.finish)
        return channel

    def test_decisions_and_joint_steps_are_distinct(self):
        chef = self.seat("Chef")
        assistant = self.seat("Assistant")
        connect = socket.socket.connect

        def local_socket(sock, path):
            self.assertEqual(path, "/role/game.sock")
            return connect(sock, str(self.root / "Chef/game.sock"))

        with patch.object(socket.socket, "connect", local_socket), ThreadPoolExecutor(1) as pool:
            client = GameClient()
            answer = pool.submit(chef.plan, [{"content": "recipe"}], "chef view")
            try:
                limit = time.monotonic() + 2
                while not (obs := client.observe())["ready"]:
                    self.assertLess(time.monotonic(), limit)
                    time.sleep(0.01)
                self.assertEqual(obs["observation"], "chef view")
                self.assertIsNone(assistant.dispatch({"op": "observe"})["observation"])
                self.assertGreater(obs["time_left_s"], 0)
                self.assertLessEqual(assistant.status()["time_left_s"], obs["time_left_s"])
                for _ in range(2):
                    result = client.step("wait(1)", expected_step=obs["step"])
                    self.assertEqual((result["step"], result["kitchen_steps"]), (1, 0))
                self.assertIn("Chef plan: wait(1)", answer.result(timeout=1)[0])
                self.progress.steps += 1
                self.assertEqual(client.status()["kitchen_steps"], 1)
                self.assertEqual(assistant.status()["kitchen_steps"], 1)
                self.assertEqual(assistant.status()["step"], 0)
            finally:
                chef.finish()

    def test_no_pending_plan_or_submission_after_expiry(self):
        role = self.seat("Chef")
        role.pending = "stale prompt"
        self.progress.deadline = time.monotonic() - 1
        obs = role.dispatch({"op": "observe"})
        self.assertTrue(obs["done"])
        self.assertFalse(obs["ready"])
        self.assertIsNone(obs["observation"])
        self.assertEqual(obs["time_left_s"], 0)
        with self.assertRaises(ValueError):
            role.dispatch({"op": "submit", "action": "wait(1)", "message": "[NOTHING]", "expected_step": 0})
        with self.assertRaisesRegex(KitchenCutoff, "time_limit"):
            role.plan([{"content": "recipe"}], "view")
        self.assertEqual(role.step, 0)

    def test_collect_interrupts_similarity_and_waiting_role(self):
        role = self.seat("Assistant")
        # Deliver the marker during each wait, after the initial cutoff check.
        def collect_during_wait(seconds):
            self.assertGreater(seconds, 0)
            self.assertLessEqual(seconds, 0.25)
            self.progress.collect.touch(exist_ok=False)

        with patch.object(role.changed, "wait", side_effect=collect_during_wait):
            with self.assertRaisesRegex(KitchenCutoff, "collected"):
                role.plan([{"content": "instructions"}], "view")
        self.assertIsNone(role.pending)
        self.assertTrue(role.status()["done"])

        def collect_during_select(readers, writers, errors, timeout):
            collect_during_wait(timeout)
            return [], [], []

        self.progress.collect = self.root / "collect-similarity"
        a, b = socket.socketpair()
        with a, b, patch("role_channel.select", side_effect=collect_during_select):
            with self.assertRaisesRegex(KitchenCutoff, "collected"):
                self.progress.wait_readable(a, timeout=30)
        self.assertTrue(role.status()["done"])
        self.assertEqual(role.step, 0)

    def test_silent_similarity_service_is_an_infrastructure_failure(self):
        a, b = socket.socketpair()
        with a, b, self.assertRaisesRegex(TimeoutError, "Similarity"):
            self.progress.wait_readable(a, timeout=0.02)
        self.assertGreater(self.progress.remaining(), 0)

    def test_only_sealed_partial_episodes_are_scored(self):
        log = self.root / "experiment_1.json"

        def status(ticks, marker=None, orders=None):
            log.write_text(json.dumps({"total_timestamp": ticks, "content": [{}] * len(ticks),
                                       "total_order_finished": orders or []}))
            return episode_status(log, "mashed_potato_and_pea_patty", marker)

        for ticks, marker in [([], "time_limit"), ([0, 2], "collected"), ([0], None), ([0], "invalid")]:
            with self.assertRaises(ValueError):
                status(ticks, marker)
        for marker in ("time_limit", "collected"):
            self.assertEqual(status([0, 1], marker), {"steps": 2, "reason": marker, "native_episode_completed": 0})
        self.assertEqual(status([0], "collected", ["mashed_potato_and_pea_patty"])["reason"], "order_delivered")
        self.assertEqual(status(list(range(120)), "time_limit")["native_episode_completed"], 1)

    def test_clock_file_updates_without_client_polling(self):
        role = self.seat("Chef")
        initial = json.loads(role.usage.read_text())
        self.assertFalse(initial["measured"])
        self.assertEqual(initial["caps"], ROLE_CAPS)
        limit = time.monotonic() + 2
        while json.loads(role.usage.read_text())["time_left_s"] >= initial["time_left_s"]:
            self.assertLess(time.monotonic(), limit)
            time.sleep(0.02)
        role.finish()
        final = json.loads(role.usage.read_text())
        self.assertTrue(final["done"])
        self.assertEqual(final["time_left_s"], 0)

    def test_clock_uses_existing_read_only_role_mounts(self):
        dockerfile = (KITCHEN / "Dockerfile").read_text()
        self.assertIn("ln -s /role/usage.json /run/rcb-limits/usage.json", dockerfile)
        tasks = EXAM / "tasks/collab-overcooked"
        for path in tasks.glob("*/environment/docker-compose.yaml"):
            compose = path.read_text()
            self.assertEqual(compose.count("context: player"), 2)
            self.assertNotIn("secrets:", compose)
            self.assertNotIn("status:/status", compose)
            caps = json.loads((path.parent / "rcb_monitor/limits.json").read_text())["caps"]
            self.assertEqual(compose.count("- rcb_limits:"), 2)  # main and the monitor
            for role in ("chef", "assistant"):
                with self.subTest(task=path.parents[1].name, role=role):
                    self.assertEqual(caps[role], ROLE_CAPS)
                    self.assertIn(f"- {role}_trusted:/role:ro", compose)


if __name__ == "__main__":
    unittest.main()
