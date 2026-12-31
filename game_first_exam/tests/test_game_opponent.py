"""Network-free integration tests for the restricted Harbor opponent path."""
import asyncio
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import game_network
import game_opponent
from game_docker import GameDockerEnvironment
from game_instructions import target
from game_offline import DockerEnvironment


def decision():
    return {"messages": [{"role": "user", "content": "select"}], "temperature": .2, "max_tokens": 8}


class OpponentTests(unittest.TestCase):
    def test_staging(self):
        exams = list((ROOT / "game_first_exam/tasks").glob("*/*-vs-llm*-standard"))
        self.assertTrue(exams)
        for exam in exams:
            with self.subTest(exam=exam.name), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(ValueError, "require restricted"):
                    game_network.stage(exam, Path(tmp), "public")
                task = game_network.stage(exam, Path(tmp), "restricted", instruction_target=target("codex"))
                compose = (task / "environment/docker-compose.yaml").read_text()
                services = game_network.validate_compose(compose)
                self.assertNotIn("KEY", compose)
                self.assertEqual(set(services), {"main", "opponent", "sim", "rcb_monitor"})
                self.assertEqual(services["opponent"]["networks"], ["backend"])
                self.assertEqual(services["sim"]["networks"], ["default", "backend"])
                self.assertEqual(game_network.policy(task)["allowed_hosts"], ["sim"])
                self.assertNotIn("opponent", (task / "tests/Dockerfile").read_text())

    def test_oracle_recovers_lost_reply_without_changing_submission(self):
        # Execute the reference program with a client that loses the first
        # reply after acceptance. A new ID or payload would be a new action.
        client = """
class GameClient:
    def __init__(self, **kwargs):
        self.accepted = None

    def observe(self):
        return {"step": 0, "done": False,
                "observation": {"observation": {"available_actions": ["0: pass"],
                                                "opponent_active": [None, None]}}}

    def step(self, action, expected_step, request_id=None):
        assert request_id and expected_step == 0
        request = (request_id, action, expected_step)
        if self.accepted is None:
            self.accepted = request
            raise ConnectionResetError("reply lost")
        assert request == self.accepted
        print("same submission")
        return {"step": 1, "done": True}
"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "game_client.py").write_text(client)
            for path in (ROOT / "game_first_exam/tasks").glob("*/*-vs-llm*-standard/solution/solve.sh"):
                with self.subTest(task=path.parents[1].name):
                    result = subprocess.run(["bash", str(path)], cwd=tmp, text=True, timeout=10,
                                            capture_output=True, check=True)
                    self.assertIn("same submission", result.stdout)

    def test_no_agent_credential_fallback(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "agent"}, clear=True):
            with self.assertRaisesRegex(ValueError, "GAME_OPPONENT_DEEPSEEK_KEY"):
                game_opponent.Opponent("trial", "image")

    def test_fixed_route_and_limits(self):
        for extra in ({"model": "other"}, {"url": "http://other"}, {"headers": {}},
                      {"max_tokens": 2049}, {"tools": [{"type": "web_search"}]}):
            with self.assertRaises(ValueError):
                game_opponent.request_body(dict(decision(), **extra))
        with patch.dict(os.environ, GAME_OPPONENT_DEEPSEEK_KEY="test-secret"), \
                patch("game_opponent.http.client.HTTPSConnection") as connection:
            service = game_opponent.Opponent("trial", "image")
            reply = connection.return_value.getresponse.return_value
            reply.status = 200
            reply.read.return_value = b'{"choices":[{"message":{"content":"1","debug":"omit"}}]}'
            self.assertEqual(service.decision(decision()), {"content": "1", "tool_calls": []})
            connection.assert_called_once_with("api.deepseek.com", timeout=85)
            method, route, body, headers = connection.return_value.request.call_args.args
            self.assertEqual((method, route), ("POST", "/chat/completions"))
            self.assertEqual(json.loads(body)["model"], "deepseek-flash")
            self.assertNotIn(b"test-secret", body)
            self.assertEqual(headers["Authorization"], "Bearer test-secret")
            reply.status = 302
            with self.assertRaisesRegex(RuntimeError, "302"):
                service.decision(decision())
            self.assertEqual(connection.return_value.request.call_count, 2)

    def test_wrong_network_or_image(self):
        service = object.__new__(game_opponent.Opponent)
        service.project, service.image = "trial", "frozen"
        for internal, image in [(False, "frozen"), (True, "substitute")]:
            info = [{"Image": image, "NetworkSettings": {"Networks": {"n": {"NetworkID": "n"}}}}]
            net = [{"Internal": internal, "Labels": {"com.docker.compose.network": "backend",
                                                   "com.docker.compose.project": "trial"}}]
            with patch("game_opponent.docker", side_effect=["container", json.dumps(info), json.dumps(net)]):
                with self.assertRaises(RuntimeError):
                    service.container()


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_opponent_starts_while_compose_waits_and_stops_with_trial(self):
        env = object.__new__(GameDockerEnvironment)
        env._offline_images = {"opponent": "image"}
        env._model_route = False
        ready = asyncio.Event()

        async def serve():
            ready.set()
            await asyncio.Event().wait()

        async def compose(command):
            if command[0] == "config":
                return SimpleNamespace(stdout="{}")
            self.assertEqual(command[-3:], ["--pull", "never", "--no-build"])
            await asyncio.wait_for(ready.wait(), 1)
            return "healthy"

        env._opponent = Mock(serve=serve, close=AsyncMock())
        with patch.object(DockerEnvironment, "_run_docker_compose_command", side_effect=compose), \
                patch("game_docker.validate_rendered") as validate:
            result = await env._run_docker_compose_command(["up", "--wait"])
            validate.assert_called_once()
            self.assertEqual(result, "healthy")
            await env._close_opponent()
            env._opponent.close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
