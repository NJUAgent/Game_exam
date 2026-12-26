"""Offline checks for Harbor, GUI actions and evidence. Never contact a model."""
import asyncio
import base64
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from harbor.agents.factory import AgentFactory
from harbor.models.agent.context import AgentContext
from harbor.models.job.config import JobConfig
from harbor.models.trajectories import Trajectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from agents.common.model import ModelError
from agents.cua.agent import CUAAgent, bundle
from agents.cua.runner import parse_action, play, screen_feedback
import efe
from game_exams import load_exam
from game_instructions import agent_instruction_record
import game_network
import task_conventions as tc

PROFILE = "canvas-rgb-v1"
CANVAS = [700, 600]


def snapshot(step=0, *, frame=b"x", done=False):
    png = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", *CANVAS) + frame
    return dict(step=step, done=done, steps_remaining=1000-step, time_left_s=15,
                observation={"image_png_base64": base64.b64encode(png).decode(), "debug": "private"})


def reply(text, finish="stop"):
    return dict(text=text, finish_reason=finish, model="deepseek-flash",
                input_tokens=12, output_tokens=5, cache_tokens=0)


class CUATests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.logs = self.root / "agent"
        self.game = Mock()
        self.game.spec.return_value = dict(protocol="game-standard/2.2", timing="native-wall-clock",
                                           capabilities=dict(images=True, action_mode="text"),
                                           canvas=CANVAS, observation_profile=PROFILE)
        self.game.observe.return_value = snapshot()
        self.cfg = dict(model_name="deepseek/deepseek-flash", instruction="Test", profile=PROFILE,
                        timeout=30, max_tokens=128, max_decisions=2, input_mode="image", controller_sha256="a"*64)
        self.job = JobConfig.model_validate_json((ROOT / "configs/harbor/cua.json").read_bytes())
        self.config = self.job.agents[0]
        self.agent = CUAAgent(logs_dir=self.logs, model_name=self.config.model_name, **self.config.kwargs)

    def events(self):
        return [json.loads(s) for s in (self.logs / "cua.jsonl").read_text().splitlines()]

    def test_fresh_screens_and_accepted_actions_match_atif(self):
        first, fresh = snapshot(), snapshot(1, frame=b"fresh")
        self.game.observe.side_effect = [first, fresh]
        self.game.step.side_effect = [snapshot(1), snapshot(2, done=True)]
        decide = Mock(side_effect=[reply('{"type":"click","x":30,"y":40}'), reply('{"type":"key","key":"Return"}')])
        with patch("agents.cua.runner.time.sleep"):
            play(self.game, self.cfg, self.logs, decide=decide)
        self.assertEqual(self.game.step.call_count, 2)
        events = self.events()
        self.assertEqual(events[-1]["reason"], "game_done")
        for i, state in enumerate([first, fresh]):
            prompt, image = decide.call_args_list[i].args[1][1]["content"]
            self.assertNotIn("private", prompt["text"])
            self.assertEqual(len(json.loads(prompt["text"])["recent_actions"]), i)
            png = state["observation"]["image_png_base64"]
            self.assertEqual(image["image_url"]["url"], "data:image/png;base64," + png)
            self.assertEqual((self.logs/f"screens/{i:06d}.png").read_bytes(), base64.b64decode(png))
            decision, ack = events[2*i+1:2*i+3]
            self.assertEqual(decision["request_id"], ack["request_id"])
            call = self.game.step.call_args_list[i]
            self.assertEqual(call.kwargs, dict(expected_step=i, request_id=ack["request_id"]))
            self.assertEqual(call.args[0], decision["action"])
        context = AgentContext()
        self.agent.populate_context_post_run(context)
        traj = Trajectory.model_validate_json((self.logs / "trajectory.json").read_bytes())
        self.assertEqual(traj.agent.name, "cua")
        self.assertEqual(context.metadata["cua"]["accepted_actions"], 2)
        self.assertEqual(context.metadata["agent_stop_reason"], events[-1]["reason"])
        self.assertEqual(context.metadata["model_finish_reason"], "stop")
        self.assertTrue(context.metadata["trajectory_complete"])
        self.assertEqual(traj.steps[3].message[1].source.path, "screens/000001.png")
        self.assertEqual(traj.extra["max_decisions"], 2)

    def test_untrusted_replies_never_execute(self):
        for value in ('[{"type":"click"}]', '{"type":"key","key":"Left","key":"Right"}',
                      '{"type":"click","x":700,"y":5}', '{"type":"finish","foo":1}',
                      '{"type":"wait","seconds":NaN}', 'click(30,40)', '{"type":"shell","command":"ls"}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_action(reply(value), CANVAS)
        decide = Mock(side_effect=[reply('{"type":"key","key":"Right"}', "length"), reply('{"type":"finish"}')])
        play(self.game, self.cfg, self.logs, decide=decide)
        self.assertIn("No input", self.events()[2]["prompt"])
        self.assertEqual(self.events()[-1]["reason"], "agent_finished")
        self.game.step.assert_not_called()

    def test_repeat_hint_never_blocks_or_substitutes_an_input(self):
        for frames in (b"aaa", b"abc", b"aba"):
            game = Mock()
            game.spec.return_value = self.game.spec.return_value
            game.observe.side_effect = [snapshot(i, frame=bytes([b])) for i, b in enumerate(frames)]
            game.step.side_effect = [snapshot(i+1) for i in range(3)]
            decide = Mock(return_value=reply('{"type":"click","x":10,"y":5}'))
            self.logs = self.root / frames.decode()
            with self.subTest(frames=frames), patch("agents.cua.runner.time.sleep"):
                play(game, dict(self.cfg, max_decisions=3), self.logs, decide=decide)
                self.assertEqual(game.step.call_count, 3)
                self.assertEqual(self.events()[-1]["reason"], "decision_limit")
                prompt = json.loads(self.events()[-3]["prompt"])
                self.assertEqual(bool(prompt["feedback"]), frames != b"abc")
                if prompt["feedback"]:
                    self.assertIn("this exact screen", prompt["feedback"])

    def test_closeout_reminder_needs_history_and_respects_budget(self):
        history = [(bytes([i]), {"type": "wait", "seconds": 1}) for i in range(3)]
        self.assertIsNone(screen_feedback([], b"new", 1, None))
        self.assertIsNone(screen_feedback(history, b"new", 4, None))
        self.assertIn("session is ending", screen_feedback(history, b"new", 3, None))
        self.assertIn("invalid", screen_feedback(history, b"new", 1, "invalid"))

    def test_decision_limit_and_wrong_canvas(self):
        self.game.step.return_value = snapshot(1)
        play(self.game, dict(self.cfg, max_decisions=1), self.logs, decide=Mock(return_value=reply('{"type":"wait","seconds":1}')))
        self.assertEqual(self.events()[-1]["reason"], "decision_limit")
        self.game.spec.return_value["canvas"] = [350, 300]
        decide = Mock()
        with self.assertRaisesRegex(ValueError, "dimensions"):
            play(self.game, self.cfg, self.root / "wrong", decide=decide)
        self.game.spec.return_value["timing"] = "action-stepped"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            play(self.game, self.cfg, self.root / "wrong", decide=decide)
        decide.assert_not_called()

    def test_no_late_action_or_hidden_retry(self):
        with patch("agents.cua.runner.time.monotonic", side_effect=[0, 1, 17, 17]):
            play(self.game, self.cfg, self.logs, decide=Mock(return_value=reply('{"type":"key","key":"Return"}')))
        self.assertEqual(self.events()[-1]["reason"], "time_limit")
        self.game.step.assert_not_called()
        decide = Mock(side_effect=ModelError("model unavailable"))
        with self.assertRaises(ModelError):
            play(self.game, self.cfg, self.root / "offline", decide=decide)
        decide.assert_called_once()
        self.game.step.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            play(self.game, self.cfg, self.root / "unknown", decide=Mock(return_value=reply('{"type":"wait","seconds":0}')))
        self.game.step.assert_called_once()

    def test_real_harbor_binding_isolation_and_default_prompt(self):
        self.assertIs(AgentFactory.get_agent_class_from_config(self.config), CUAAgent)
        from agent_fixtures import canvas_exam
        exam = canvas_exam(self.root / "source")
        who = efe._instruction_target(self.job, {}, [exam])
        staged = game_network.stage(exam.path, self.root / "job", "restricted", instruction_target=who)
        record = agent_instruction_record(staged, tc.task_toml(staged), self.config)
        self.assertEqual(record["source"], "instructions/cua.md")
        self.assertNotIn("coding-agent tools", (staged / "instruction.md").read_text())
        self.assertFalse((staged / "instructions").exists())
        other = JobConfig(agents=[{"name": "codex"}])
        plain = game_network.stage(exam.path, self.root / "legacy", "restricted",
                                   instruction_target=efe._instruction_target(other, {}, [exam]))
        self.assertIn("coding-agent tools", (plain / "instruction.md").read_text())
        env = Mock(environment_dir=staged / "environment", default_user=None, upload_dir=AsyncMock(),
                   upload_file=AsyncMock())
        self.agent.exec_as_agent = AsyncMock()
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "unit-test", "OPENAI_API_KEY": "judge"}, clear=True):
            asyncio.run(self.agent.configure(env))
            asyncio.run(self.agent.run("exam", env, Mock()))
        run = self.agent.exec_as_agent.call_args.kwargs
        self.assertEqual(run["env"], {"DEEPSEEK_API_KEY": "unit-test"})
        self.assertNotIn("unit-test", run["command"])
        path = self.root / "controller"
        self.assertEqual(self.agent.controller_sha256, bundle(path, exam.benchmark))
        self.assertEqual({str(p.relative_to(path)) for p in path.rglob("*.py")},
                         {"gen.py", "agents/__init__.py", "agents/common/__init__.py", "agents/common/model.py",
                          "agents/cua/__init__.py", "agents/cua/tools.py"})
        env.environment_dir = plain / "environment"
        with self.assertRaises(ValueError):
            asyncio.run(self.agent.configure(env))
        self.config.kwargs.clear()
        with self.assertRaisesRegex(ValueError, "interface"):
            efe._instruction_target(self.job, {}, [exam])


if __name__ == "__main__":
    unittest.main()
