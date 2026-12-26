"""External window contracts, offline. No desktop, API key, model or Docker daemon needed."""
import asyncio
import base64
import csv
from collections import deque
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from harbor.agents.factory import AgentFactory
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.agent.context import AgentContext
from harbor.models.job.config import JobConfig
from harbor.models.job.lock import build_trial_lock
from harbor.models.task.task import Task
from harbor.models.trial.config import TrialConfig
from harbor.models.trial.paths import TrialPaths
from harbor.models.trial.result import TrialResult
from harbor.tasks.client import TaskDownloadResult

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from agents.cua.bridge import serve
from agents.cua.viewer import ViewerAgent, exchange
from agents.cua.window import Window, fit, keyboard, project
from game_agent_config import effective_agent_id, validate_game_sources
from game_evidence import delivery_record
from game_exams import load_exam
from game_reports import report_record, summarize_trial, write_report
from game_runtime import report_code_metadata
import efe
import game_network
import task_conventions as tc


def frame(step, token=b"x", *, left=10, done=False):
    data = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", 700, 600) + token
    return dict(step=step, done=done, time_left_s=left, steps_remaining=1000-step,
                observation=dict(image_png_base64=base64.b64encode(data).decode(), internal="hidden"))


class ViewerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.game = Mock()
        self.game.spec.return_value = dict(protocol="game-standard/2.2", timing="native-wall-clock",
                                           observation_profile="pilot", canvas=[700, 600],
                                           capabilities=dict(images=True, action_mode="text"))
        self.game.observe.return_value = frame(0)
        self.packets = []

    def send(self, *commands):
        raw = b"".join(json.dumps(c).encode()+b"\n" for c in commands)
        serve(self.game, "pilot", "window-test", self.tmp, io.BytesIO(raw), self.packets.append)

    def test_native_and_resized_clicks_and_margins(self):
        canvas = (700, 600)
        rect = fit(canvas, (700, 600))
        self.assertEqual(project(190, 225, rect, canvas), (190, 225))
        rect = fit(canvas, (544, 471))
        self.assertEqual(project(163, 305, rect, canvas), (210, 390))
        rect = fit(canvas, (1500, 1200))
        self.assertEqual(project(50, 0, rect, canvas), (0, 0))
        self.assertEqual(project(1449, 1199, rect, canvas), (699, 599))
        for xy in [(49, 0), (1450, 600), (300, -1), (300, 1200)]:
            self.assertIsNone(project(*xy, rect, canvas))

    def test_keyboard_only_for_supported_keys_and_text(self):
        self.assertEqual(keyboard("BackSpace", "\b", 0), dict(type="key", key="BackSpace"))
        self.assertEqual(keyboard("z", "Z", 1), dict(type="type", text="Z"))
        for args in [("x", "x", 4), ("v", "v", 8), ("Escape", "\x1b", 0), ("", "汉", 0)]:
            self.assertIsNone(keyboard(*args))

    def test_key_burst_preserves_order_and_does_not_cross_frames(self):
        ui = object.__new__(Window)
        ui.frame, ui.pending, ui.closing, ui.confirm = 3, deque(), False, None
        for c in "Ab":
            ui.enqueue(keyboard(c, c, 0))
        ui.frame += 1
        ui.enqueue(keyboard("c", "c", 0))
        ui.enqueue(keyboard("Left", "", 0))
        ui.closing = True
        ui.enqueue(keyboard("d", "d", 0))
        self.assertEqual([a["action"] for a in ui.pending],
                         [dict(type="type", text="Ab"), dict(type="type", text="c"), dict(type="key", key="Left")])

    def test_refresh_is_free_and_click_bound_to_displayed_frame(self):
        self.game.observe.side_effect = [frame(0, b"shown"), frame(0, b"new")]
        self.game.step.return_value = frame(1)
        action = dict(type="click", x=120, y=410)
        self.send({"observe": True}, dict(frame=0, action=action), {"finish": True})
        self.game.step.assert_called_once()
        call = self.game.step.call_args
        self.assertEqual(json.loads(call.args[0]), action)
        self.assertEqual(call.kwargs["expected_step"], 0)
        self.assertNotIn("hidden", json.dumps(self.packets))
        start, ack, end = map(json.loads, (self.tmp / "viewer.jsonl").read_text().splitlines())
        self.assertEqual(ack["request_id"], call.kwargs["request_id"])
        self.assertTrue((self.tmp / ack["image"]).read_bytes().endswith(b"shown"))
        self.assertEqual((start["operator"], ack["step"], end["reason"]), ("window-test", 1, "operator_finished"))

    def test_end_prevents_more_input(self):
        self.game.step.return_value = frame(1, done=True)
        cmd = dict(frame=0, action=dict(type="key", key="Left"))
        self.send(cmd, cmd)
        self.game.step.assert_called_once()
        self.assertEqual(self.packets[-1]["end"]["reason"], "game_done")

    def test_at_deadline_do_not_submit(self):
        self.game.observe.return_value = frame(0, left=0)
        self.send(dict(frame=0, action=dict(type="key", key="Left")))
        self.game.step.assert_not_called()
        self.assertEqual(self.packets[-1]["end"]["reason"], "time_limit")

    def test_future_frame_and_malformed_commands_rejected(self):
        with self.assertRaises(ValueError):
            self.send(dict(frame=2, action=dict(type="click", x=10, y=10)))
        self.game.step.assert_not_called()

    def test_no_replay_on_uncertain_response(self):
        self.game.step.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.send(dict(frame=0, action=dict(type="click", x=20, y=30)))
        self.game.step.assert_called_once()

    def test_abnormal_disconnect_is_not_finish(self):
        with self.assertRaisesRegex(RuntimeError, "disconnected"):
            self.send()
        self.game.step.assert_not_called()

    def test_incompatible_canvas(self):
        self.game.spec.return_value["canvas"] = [600, 700]
        with self.assertRaisesRegex(ValueError, "size mismatch"):
            self.send({"finish": True})
        self.assertFalse(self.packets)

    def test_pipe_drops_unterminated_messages(self):
        src, dst = Mock(), Mock()
        src.stdout.readline = AsyncMock(return_value=b"unterminated")
        with self.assertRaises(RuntimeError):
            asyncio.run(exchange(src, dst, 4096, 1))
        dst.stdin.write.assert_not_called()

    def _stage_viewer(self, paths=(), texts=(), *, job=None):
        if job is None:
            job = JobConfig.model_validate_json((ROOT / "configs/harbor/cua-viewer.json").read_bytes())
        job.extra_instruction_paths = list(paths)
        job.extra_instructions = list(texts)
        cfg = job.agents[0]
        self.assertIs(AgentFactory.get_agent_class_from_config(cfg), ViewerAgent)
        self.assertFalse(cfg.model_name or cfg.extra_allowed_hosts)
        from agent_fixtures import canvas_exam
        exam = canvas_exam(self.tmp / "source")
        target = efe._instruction_target(job, {}, [exam])
        staged = game_network.stage(exam.path, self.tmp / "copy", "restricted", instruction_target=target)
        trial_paths = TrialPaths(self.tmp / "trial")
        trial_paths.mkdir()
        trial = TrialConfig(task={"path": staged}, agent=cfg, trial_name="trial", trials_dir=self.tmp,
                            extra_instruction_paths=paths, extra_instructions=texts)
        lock = build_trial_lock(trial_config=trial, task_download_result=TaskDownloadResult(
            path=staged, download_time_sec=0, cached=True))
        trial_paths.config_path.write_text(trial.model_dump_json())
        trial_paths.lock_path.write_text(lock.model_dump_json(exclude_none=True))
        env = Mock(spec=DockerEnvironment, environment_dir=staged / "environment", trial_paths=trial_paths)
        env.upload_dir = AsyncMock()
        agent = AgentFactory.create_agent_from_config(cfg, logs_dir=trial_paths.agent_dir)
        return agent, env, job, exam, staged

    def test_real_harbor_staging_without_credentials(self):
        agent, env, job, _, staged = self._stage_viewer()
        instruction = Task(staged).instruction
        self.assertIn("Click Finish", instruction)
        self.assertNotIn("JSON", instruction)
        self.assertFalse((staged / "instructions").exists())
        def uploaded(path, remote):
            self.assertEqual(remote, "/app/output")
            self.assertEqual({f.name for f in Path(path).iterdir()}, {"gen.py", "tools.py"})
        env.upload_dir = AsyncMock(side_effect=uploaded)
        asyncio.run(agent.setup(env))
        env.upload_dir.assert_awaited_once()
        with self.assertRaisesRegex(ValueError, "instruction"):
            asyncio.run(agent.run("another prompt", env, Mock()))
        with patch("agents.cua.viewer.session", new_callable=AsyncMock, return_value={}) as session:
            asyncio.run(agent.run(instruction, env, AgentContext()))
            session.assert_awaited_once()
        other = load_exam(tc.task_dir("minihack-room-i01-standard"))
        with self.assertRaises((SystemExit, ValueError)):
            efe._instruction_target(job, {}, [other])

    def test_viewer_via_native_agent_flag(self):
        job = validate_game_sources(["-a", ViewerAgent.import_path(), "--ak", "interface=canvas"])
        cfg = job.agents[0]
        self.assertEqual(cfg.name, ViewerAgent.import_path())
        self.assertIsNone(cfg.import_path)
        agent, env, _, _, _ = self._stage_viewer(job=job)
        asyncio.run(agent.setup(env))
        env.upload_dir.assert_awaited_once()
        self._check_viewer_report(cfg)

    def test_viewer_still_rejects_lock_with_different_agent_config(self):
        agent, env, *_ = self._stage_viewer()
        path = env.trial_paths.config_path
        trial = TrialConfig.model_validate_json(path.read_bytes())
        trial.agent.name, trial.agent.import_path = trial.agent.import_path, None
        path.write_text(trial.model_dump_json())
        with self.assertRaisesRegex(ValueError, "trial lock"):
            asyncio.run(agent.setup(env))
        env.upload_dir.assert_not_awaited()

    def test_custom_display_name_does_not_claim_viewer_identity(self):
        from game_reports import _viewer_attribution
        other = {"name": ViewerAgent.import_path(), "import_path": "example:OtherAgent"}
        gaps = []
        self.assertEqual(_viewer_attribution({"config": {"agent": other}}, gaps), {})
        self.assertEqual(gaps, [])

    def test_window_reports_separate_game_score_and_operator_identity(self):
        agent = JobConfig.model_validate_json((ROOT / "configs/harbor/cua-viewer.json").read_bytes()).agents[0]
        self._check_viewer_report(agent)

    def _check_viewer_report(self, agent):
        from agent_fixtures import canvas_exam
        exam = canvas_exam(self.tmp / "source")
        trial = self.tmp / "viewer-trial"
        (trial / "verifier").mkdir(parents=True)
        (trial / "verifier/metrics.json").write_text('{"native_metrics": {"native_score": 125}}')
        result_path = trial / "result.json"
        snapshot = dict(suite="fixture", agent=effective_agent_id(agent), model=None, images_complete=True,
                        tasks={exam.name: report_record(exam.instance, exam.mode, "fixture")},
                        report_code_sha256=report_code_metadata())
        for operator in ("external", "window-test"):
            with self.subTest(operator=operator):
                if operator == "window-test":
                    agent.kwargs["operator"] = operator
                metadata = dict(operator=operator, operator_verified=False)
                native = TrialResult.model_validate(dict(
                    task_name=exam.name, trial_name=trial.name, trial_uri=trial.as_uri(),
                    task_id={"path": exam.path}, task_checksum="fixture",
                    config=dict(task={"path": exam.path}, trial_name=trial.name, agent=agent),
                    agent_info=dict(name=ViewerAgent.name(), version="1"),
                    agent_result=AgentContext(metadata={"viewer": metadata}),
                    verifier_result=dict(rewards=dict(success=1, steps=4, primary_score=125))))
                original = native.model_dump_json()
                result_path.write_text(original)
                write_report(self.tmp, {**snapshot, "operator": operator})
                self.assertEqual(result_path.read_text(), original)
                summary = json.loads((self.tmp / "summary.json").read_text())
                group = summary["benchmarks"][exam.benchmark]
                self.assertEqual(summary["report_status"], "complete")
                self.assertEqual(group["macro_primary_score"], 125)
                for row in (summary, group, summary["trials"][0]):
                    self.assertEqual(row["operator"], operator)
                    self.assertIs(row["operator_verified"], False)
                    self.assertIs(row["window_test"], operator == "window-test")
                    self.assertIs(row["model_attribution_allowed"], False)
                with (self.tmp / "episodes.csv").open() as stream:
                    episode, = csv.DictReader(stream)
                self.assertEqual(episode["operator"], operator)
                self.assertEqual(episode["operator_verified"], "False")
                self.assertEqual(episode["window_test"], str(operator == "window-test"))
                self.assertEqual(episode["model_attribution_allowed"], "False")
                report = (self.tmp / "REPORT.md").read_text()
                self.assertIn(f"Operator {operator} (identity unverified)", report)
                self.assertEqual("Window integration test only" in report, operator == "window-test")
                self.assertNotIn("fixed-model", report)

        # The native lock identifies a test even when execution metadata is missing or conflicting.
        for info, gap in (({}, "viewer_operator_metadata_missing"),
                          ({"viewer": {"operator": "external", "operator_verified": False}},
                           "viewer_operator_metadata_conflict"),
                          ({"viewer": {"operator": "window-test", "operator_verified": True}},
                           "viewer_operator_metadata_conflict")):
            native.agent_result.metadata = info
            result_path.write_text(native.model_dump_json())
            row = summarize_trial(result_path)
            self.assertIn(gap, row["evidence_gaps"])
            self.assertTrue(row["score_valid"] and row["window_test"])
            self.assertFalse(row["operator_verified"] or row["evidence_complete"])
            self.assertEqual(row["native_metrics"]["native_score"], 125)

    def test_viewer_accepts_only_exact_preview_with_locked_file_and_inline_extras(self):
        extra = self.tmp / "extra.md"
        extra.write_bytes(b"First addition.\r\n")
        agent, env, job, exam, staged = self._stage_viewer([extra], ["Second addition.", "最后一条。"])
        preview = io.StringIO()
        with redirect_stdout(preview):
            efe._preview_instructions([exam], efe._instruction_target(job, {}, [exam]), "restricted", job)
        text = Task(staged, extra_instruction_paths=job.extra_instruction_paths,
                    extra_instructions=job.extra_instructions).instruction
        self.assertEqual(preview.getvalue().partition("\n")[2], text + "\n")
        record = delivery_record(staged, tc.task_toml(staged), job)
        asyncio.run(agent.setup(env))
        context = AgentContext()
        with patch("agents.cua.viewer.session", new_callable=AsyncMock,
                   return_value={"reason": "operator_finished"}) as session:
            for other in (Task(staged).instruction, text + "!", text.replace("Second", "Changed")):
                with self.assertRaisesRegex(ValueError, "instruction"):
                    asyncio.run(agent.run(other, env, context))
            session.assert_not_awaited()
            asyncio.run(agent.run(text, env, context))
            session.assert_awaited_once()
            self.assertEqual(session.await_args.args[1], text)
        self.assertEqual(context.metadata["agent_stop_reason"], "operator_finished")
        self.assertEqual(context.metadata["viewer"]["harbor_instruction_sha256"],
                         record["harbor_instruction_sha256"])

    def test_changed_extra_rejected_before_controller_upload(self):
        extra = self.tmp / "extra.md"
        extra.write_text("Original.")
        agent, env, *_ = self._stage_viewer([extra])
        extra.write_text("Changed.")
        with self.assertRaisesRegex(ValueError, "extra instructions"):
            asyncio.run(agent.setup(env))
        env.upload_dir.assert_not_awaited()

    def test_same_text_from_different_source_rejected(self):
        extra = self.tmp / "extra.md"
        extra.write_text("Original.")
        agent, env, *_ = self._stage_viewer([extra])
        path = env.trial_paths.config_path
        trial = TrialConfig.model_validate_json(path.read_bytes())
        trial.extra_instruction_paths = []
        trial.extra_instructions = [extra.read_text()]
        path.write_text(trial.model_dump_json())
        with self.assertRaisesRegex(ValueError, "extra instructions"):
            asyncio.run(agent.setup(env))
        env.upload_dir.assert_not_awaited()

    def test_changed_staged_instruction_rejected_before_controller_upload(self):
        agent, env, _, _, staged = self._stage_viewer()
        (staged / "instruction.md").write_text("Changed.")
        with self.assertRaisesRegex(ValueError, "trial lock"):
            asyncio.run(agent.setup(env))
        env.upload_dir.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
