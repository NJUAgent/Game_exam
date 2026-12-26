"""Offline turn-by-turn contracts for the two Direct pilots and the installed controller."""
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from harbor.agents.factory import AgentFactory
from harbor.agents.installed.base import AgentAuthenticationError
from harbor.models.model_api_format import ModelApiFormat
from harbor.models.job.config import JobConfig

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from agents.common.model import ModelError, ModelTimeout
from agents.direct.agent import DirectModelAgent, bundle
from agents.direct.runner import play
from game_exams import load_exam
from game_instructions import agent_instruction_record
import efe
import game_network
import prepare_games
import task_conventions as tc


def fake_game(mode="text"):
    game = Mock()
    actions = ["N", "E"] if mode == "text" else ["LEFT", "FIRE"]
    game.spec.return_value = dict(
        protocol="game-standard/2.2", timing="action-stepped",
        observation_profile="player-crop-9x9-v1" if mode == "text" else "native-rgb-v1",
        capabilities=dict(images=mode == "image", action_mode="enum"),
        action_schema=dict(type="string", enum=actions))
    if mode == "text":
        obs = dict(chars_crop=[[46] * 9 for _ in range(9)], glyphs_crop=[], colors_crop=[],
                   specials_crop=[], blstats=[2, 3], message=[72, 105, 0, 97])
        obs["chars_crop"][4][4] = 64
    else:
        obs = {"image_png_base64": base64.b64encode(b"\x89PNG\r\n\x1a\nimage").decode()}
    obs["private_debug_field"] = "do not forward"
    snapshot = dict(step=0, time_left_s=18, steps_remaining=None, observation=obs, done=False)
    game.observe.return_value = snapshot
    game.step.side_effect = [dict(snapshot, step=1, done=False), dict(snapshot, step=2, done=True)]
    return game


class DirectController(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.logs = Path(tmp.name)
        # Use the actual formatter packaged for the agent, with no engine imports.
        bundle(self.logs / "controller", "minihack", "text")
        self.enterContext(patch.object(sys, "path", [str(self.logs / "controller"), *sys.path]))
        self.addCleanup(sys.modules.pop, "benchmark_observation", None)
        self.cfg = dict(instruction="test task", input_mode="text", model_name="deepseek/deepseek-flash",
                        profile="player-crop-9x9-v1", controller_sha256="abc", max_tokens=16, timeout=30)
        self.reply = dict(text="E", model="deepseek-flash", finish_reason="stop",
                          input_tokens=100, output_tokens=1, cache_tokens=10)

    def events(self):
        return list(map(json.loads, (self.logs / "direct.jsonl").read_text().splitlines()))

    def test_one_initial_observation_and_one_decision_per_step(self):
        game = fake_game()
        predict = Mock(side_effect=[self.reply, dict(self.reply, text="  N\n")])
        play(game, self.cfg, self.logs, decide=predict)
        game.observe.assert_called_once()
        self.assertEqual(predict.call_count, 2)
        self.assertEqual(game.step.call_count, 2)
        events = self.events()
        for i, action in enumerate(("E", "N")):
            call = predict.call_args_list[i]
            self.assertTrue(0 < call.kwargs["timeout"] <= 18)
            self.assertEqual(call.kwargs["max_tokens"], 16)
            system, user = call.args[1]
            self.assertEqual(system, dict(role="system", content="test task"))
            self.assertNotIn("do not forward", user["content"])
            text = json.loads(user["content"])
            self.assertEqual(text["message"], "Hi")
            self.assertEqual(text["map"][4], "....@....")
            self.assertEqual(text["previous_action"], None if not i else "E")
            decision, ack = events[1 + 2*i:3 + 2*i]
            self.assertEqual(decision["request_id"], ack["request_id"])
            submitted = game.step.call_args_list[i]
            self.assertEqual(submitted.args, (action,))
            self.assertEqual(submitted.kwargs, dict(expected_step=i, request_id=ack["request_id"]))
        self.assertNotEqual(events[1]["request_id"], events[3]["request_id"])
        self.assertEqual(events[-1]["reason"], "game_done")

    def test_image_is_native_png_with_no_textual_state_or_history(self):
        game = fake_game("image")
        predict = Mock(return_value=dict(self.reply, text="FIRE"))
        play(game, dict(self.cfg, input_mode="image", profile="native-rgb-v1"), self.logs, decide=predict)
        for i, call in enumerate(predict.call_args_list):
            system, user = call.args[1]
            text, image = user["content"]
            self.assertEqual(set(json.loads(text["text"])),
                             {"step", "previous_action", "actions", "time_left_s", "steps_remaining"})
            original = game.observe.return_value["observation"]["image_png_base64"]
            self.assertEqual(image["image_url"]["url"], "data:image/png;base64," + original)
            self.assertEqual((self.logs / f"screens/{i:06d}.png").read_bytes(), base64.b64decode(original))

    def test_invalid_or_truncated_reply_never_executes(self):
        for i, reply in enumerate((dict(self.reply, text="E; echo 1"), dict(self.reply, text="E N"),
                                   dict(self.reply, text="e"), dict(self.reply, finish_reason="length"))):
            game = fake_game()
            path = self.logs / str(i)
            play(game, self.cfg, path, decide=Mock(return_value=reply))
            game.step.assert_not_called()
            self.assertIn('"invalid_action"', (path / "direct.jsonl").read_text())

    def test_no_calls_after_expiry_or_done(self):
        decide = Mock()
        for i, flags in enumerate(({"time_left_s": 0}, {"done": True})):
            game = fake_game()
            game.observe.return_value.update(flags)
            play(game, self.cfg, self.logs / str(i), decide=decide)
        decide.assert_not_called()
        game.step.assert_not_called()

    def test_mismatched_interface_fails_before_first_request(self):
        wrong_timing = fake_game()
        wrong_timing.spec.return_value["timing"] = "realtime"
        for game in (fake_game("image"), wrong_timing):
            with self.assertRaisesRegex(ValueError, "incompatible"):
                play(game, self.cfg, self.logs, decide=Mock())
            game.observe.assert_not_called()

    def test_model_failure_and_uncertain_delivery_do_not_retry(self):
        game = fake_game()
        decide = Mock(side_effect=ModelError("connection failed"))
        with self.assertRaises(ModelError):
            play(game, self.cfg, self.logs, decide=decide)
        self.assertEqual(self.events()[-1]["reason"], "model_error")
        game.step.assert_not_called()
        game.step.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            play(game, self.cfg, self.logs / "uncertain", decide=Mock(return_value=self.reply))
        self.assertEqual(game.step.call_count, 1)

    def test_native_profiles_and_credential_scope(self):
        for mode, suffix in [("text", "llm"), ("image", "vlm")]:
            job = JobConfig.model_validate_json((ROOT / f"configs/harbor/direct-{suffix}.json").read_bytes())
            config = job.agents[0]
            cls = AgentFactory.get_agent_class_from_config(config)
            self.assertIs(cls, DirectModelAgent)
            agent = cls(logs_dir=self.logs, model_name=config.model_name, **config.kwargs)
            from agent_fixtures import image_prompt
            path = tc.task_dir("minihack-room-i01-standard") if mode == "text" else image_prompt(self.logs / "source")
            exam = load_exam(path)
            who = efe._instruction_target(job, {}, [exam])
            self.assertEqual(who.agent_type, "direct_" + suffix)
            task = game_network.stage(exam.path, self.logs / "tasks", "restricted", instruction_target=who)
            env = Mock(default_user=None, environment_dir=task / "environment",
                       upload_file=AsyncMock(), upload_dir=AsyncMock())
            agent.exec_as_agent = AsyncMock()
            with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "dummy-demo-key"}, clear=True):
                asyncio.run(agent.configure(env))
                asyncio.run(agent.run("exam", env, Mock()))
            call = agent.exec_as_agent.call_args
            self.assertEqual(call.kwargs["env"], {"DEEPSEEK_API_KEY": "dummy-demo-key"})
            self.assertNotIn("dummy-demo-key", call.kwargs["command"])
            self.assertEqual(agent.controller_sha256, bundle(self.logs / mode, exam.benchmark, mode))
            self.assertTrue((self.logs / mode / "gen.py").is_file())
            self.assertEqual((self.logs / mode / "benchmark_observation.py").is_file(), mode == "text")

    def test_transport_does_not_borrow_another_providers_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "dummy-openai-key"}, clear=True):
            agent = DirectModelAgent(logs_dir=self.logs, input_mode="text",
                                     model_name="deepseek/deepseek-flash",
                                     model_api_format=ModelApiFormat.OPENAI_CHAT_COMPLETIONS)
            with self.assertRaisesRegex(AgentAuthenticationError, "DEEPSEEK_API_KEY"):
                asyncio.run(agent.run("exam", Mock(), Mock()))

    def test_session_deadline_is_distinct_from_api_timeout(self):
        game = fake_game()
        game.observe.return_value["time_left_s"] = 2.0
        decide = Mock(side_effect=ModelTimeout("request timed out"))
        with patch("agents.direct.runner.time.monotonic", side_effect=[0, 0.5, 2.1]):
            play(game, self.cfg, self.logs, decide=decide)
        self.assertEqual(decide.call_args.kwargs["timeout"], 1.5)
        self.assertEqual(self.events()[-1]["reason"], "time_limit")
        with patch("agents.direct.runner.time.monotonic", side_effect=[0, 0.1, 1.1]):
            with self.assertRaises(ModelTimeout):
                play(game, dict(self.cfg, timeout=1), self.logs / "early", decide=decide)
        game.step.assert_not_called()

    def test_default_job_is_still_usable_but_cannot_be_reused_for_direct(self):
        suite = prepare_games.load_suite_index("minihack")
        rows = [row for row in suite["tasks"] if row["name"] == "minihack-room-i01-standard"]
        plans = prepare_games.preflight_selection(suite, rows)
        job = JobConfig.model_validate_json((ROOT / "configs/harbor/direct-llm.json").read_text())
        for network in ("restricted", "public"):
            path = prepare_games.prepare(suite, plans, rows, self.logs / f"{network}.json",
                                         network=network, build_images=False)
            task = JobConfig.model_validate_json(path.read_bytes()).tasks[0].path
            config = tc.task_toml(task)
            self.assertFalse((task / "instructions").exists())
            self.assertEqual(agent_instruction_record(task, config, JobConfig().agents[0])["source"], "instruction.md")
            with self.assertRaisesRegex(ValueError, "prepare this agent"):
                agent_instruction_record(task, config, job.agents[0])
            agent = DirectModelAgent(logs_dir=self.logs, model_name="deepseek/deepseek-flash", input_mode="text")
            with self.assertRaisesRegex(ValueError, "prepare this agent"):
                asyncio.run(agent.configure(Mock(environment_dir=task / "environment")))


if __name__ == "__main__":
    unittest.main()
