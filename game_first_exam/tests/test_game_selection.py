"""Game CLI boundaries. No Docker daemon, model or network required."""
import asyncio
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import efe
import game_run_status as status
import game_selection
import run_games
import task_conventions as tc

ROOM = tc.task_dir("minihack-room-i01-standard")
RIVER = tc.task_dir("minihack-river-i01-standard")
SUITE = ["--game-suite", "minihack", "--standard", "--family", "room"]


class SelectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.copy = shutil.copytree(ROOM, self.root / ROOM.name)
        body = self.copy / "instruction.md"
        body.write_text("LOCAL COPY ONLY\n" + body.read_text())
        (self.copy / "DIGEST").write_text(tc.digest(self.copy) + "\n")

    def cli(self, args, expected=0):
        with (patch("efe.prepull") as pull, patch("efe.harbor") as launch,
              patch("prepare_games.monitor_image.ensure"), patch("prepare_games.files_image.build") as build,
              redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err):
            self.assertEqual(efe.run(args), expected, err.getvalue())
            launch.assert_not_called()
            pull.assert_not_called()
            build.assert_not_called()
        return out.getvalue()

    def test_report_contract_precedes_preparation_for_launch_and_preview(self):
        config = json.loads((ROOT / "configs/harbor/oracle.json").read_text())
        profile = self.root / "profile.json"
        for flags in ([], ["--dry-run"], ["--print-config"]):
            for change, args, error in (
                ({"n_samples": 2}, SUITE, "one attempt"),
                ({"retry": {"max_retries": 1}}, SUITE, "no automatic retries"),
                ({"verifier": {"disable": True}}, SUITE, "verification"),
                ({}, ["--game-suite", "minihack", "--family", "room"], "one execution mode"),
            ):
                profile.write_text(json.dumps({**config, **change}))
                with (self.subTest(flags=flags, change=change), patch("efe.prepull") as pull,
                      patch("efe.harbor") as launch, redirect_stderr(io.StringIO()) as err):
                    rc = efe.run([*args, "-c", str(profile), "--plugin", status.PLUGIN, *flags])
                    self.assertEqual(rc, 2, err.getvalue())
                    self.assertIn(error, err.getvalue())
                    launch.assert_not_called()
                    pull.assert_not_called()

    def test_local_path_is_not_looked_up_by_name(self):
        with patch("prepare_games.load_suite_index", side_effect=AssertionError):
            for flags in (["-p", str(self.copy)], ["--path=" + str(self.copy)], ["-p" + str(self.copy)]):
                self.assertEqual(self.cli([*flags, "--standard", "--list"]).strip(), ROOM.name)
            args = ["-p", str(self.copy), "--standard", "--family=room", "--benchmark", "MiniHack"]
            self.assertIn("LOCAL COPY ONLY", self.cli(args + ["--show-instruction"]))
            self.cli(["-p", str(self.copy), "--privileged", "--list"], 2)
        self.cli([*SUITE, "-p", str(self.copy), "--list"], 2)
        self.assertEqual(self.cli([*SUITE, "-p", str(ROOM), "--list"]).strip(), ROOM.name)

    def test_preview_uses_native_instruction_including_extras_in_order(self):
        extra = self.root / "extra.md"
        extra.write_text("FILE TEXT")
        args = ["-p", str(self.copy), "--show-instruction", "--extra-instruction", "INLINE TEXT",
                "--extra-instruction-path", str(extra)]
        self.assertTrue(self.cli(args).rstrip().endswith("FILE TEXT\n\nINLINE TEXT"))
        extra.unlink()
        self.cli(args, 2)

    def test_both_network_profiles_check_budget_before_staging(self):
        config = self.copy / "task.toml"
        config.write_text(config.read_text().replace("timeout_sec = 600.0", "timeout_sec = 420.0"))
        (self.copy / "DIGEST").write_text(tc.digest(self.copy) + "\n")
        args = ["-p", str(self.copy), "-a", "oracle", "--show-instruction", "--game-network"]
        with patch("game_network.stage") as stage:
            for mode in ("public", "restricted"):
                self.cli([*args, mode], 2)
            stage.assert_not_called()
        tc.normalize(self.copy)
        for mode in ("public", "restricted"):
            self.assertIn("You have 420 seconds", self.cli([*args, mode]))

    def test_listing_limits_reads_and_does_not_run_preflight(self):
        with (patch("game_preflight.validate_task") as check, patch("files_image.oci") as oci,
              patch("task_conventions.task_toml", wraps=tc.task_toml) as read):
            out = self.cli(["--game-suite", "minihack", "--for-agent-type", "coding", "-l1", "--list"])
            self.assertEqual(out.strip(), ROOM.name)
            read.assert_called_once_with(ROOM.resolve())
            check.assert_not_called()
            oci.assert_not_called()
        with patch("task_conventions.task_toml", return_value={}):
            self.cli([*SUITE, "--for-agent-type", "coding", "--list"], 2)

    def test_profile_cannot_mutate_selection_before_any_build(self):
        profile = self.root / "profile.json"
        for fields in ({"tasks": [{"path": str(RIVER)}]}, {"tasks": []}, {"datasets": [{"path": str(RIVER.parent)}]}):
            profile.write_text(json.dumps({"agents": [{"name": "oracle"}], **fields}))
            for source in (SUITE, ["-p", str(self.copy)]):
                with self.subTest(fields=fields, source=source), patch("game_preflight.validate_task") as check:
                    self.cli([*source, "-c", str(profile)], 2)
                    check.assert_not_called()

    def test_plain_path_without_checkout_does_not_use_registry(self):
        plain = ["-p", str(self.root), "--print-config"]
        with patch.dict(sys.modules, {"task_conventions": None}):
            self.assertFalse(game_selection.needs_checkout(plain))
            self.assertIsNone(game_selection.select(plain, None))
            self.assertTrue(game_selection.needs_checkout([*plain, "--all"]))

    def test_prebuilt_reports_check_the_same_contract_without_running_plugins(self):
        profile = self.root / "job.json"
        config = dict(schema_version=2, tasks=[{"path": str(self.copy)}], agents=[{"name": "oracle"}])
        for option in ("--dry-run", "--print-config"):
            args = ["-c", str(profile), "--plugin=" + status.PLUGIN, option]
            for change, error in [({"n_samples": 2}, "one attempt"),
                                  ({"agents": [{"name": "oracle", "kwargs": {
                                      "prompt_template_path": str(self.root / "absent")}}]}, "prompt_template_path")]:
                profile.write_text(json.dumps({**config, **change}))
                with patch("efe.harbor") as launch, redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(efe.run(args), 2)
                    self.assertIn(error, err.getvalue())
                    launch.assert_not_called()
            profile.write_text(json.dumps(config))
            with patch("efe.harbor", return_value=0) as launch, patch("game_network.inferred_model_host") as infer:
                self.assertEqual(efe.run(args), 0)
                launch.assert_called_once()
                infer.assert_not_called()

    def test_native_previews_do_not_prepare_images_or_leave_job_copies(self):
        for option in ("--print-config", "--dry-run"):
            for source, names in ((SUITE, [ROOM.name]), (["-p", str(self.copy)], [ROOM.name]),
                                  (["-p", str(self.copy), "-p", str(RIVER)], [ROOM.name, RIVER.name])):
                staged = []

                def inspect(argv, app):
                    self.assertIn(option, argv)
                    if "-p" in argv:
                        staged.append(Path(argv[argv.index("-p") + 1]))
                    else:
                        config = json.loads(Path(argv[argv.index("-c") + 1]).read_text())
                        staged.extend(Path(t["path"]) for t in config["tasks"])
                    self.assertEqual([p.name for p in staged], names)
                    body = (staged[0] / "instruction.md").read_text()
                    self.assertEqual("LOCAL COPY ONLY" in body, source != SUITE)
                    return 0

                with (self.subTest(option=option, source=source), patch("efe.prepull") as pull,
                      patch("prepare_games.monitor_image.ensure"), patch("prepare_games.files_image.build") as build, patch("prepare_games.prepare_shared_sims") as sims,
                      patch("efe.harbor", side_effect=inspect) as native):
                    self.assertEqual(efe.run([*source, option, "-a", "oracle", "--plugin=" + status.PLUGIN]), 0)
                    native.assert_called_once()
                    pull.assert_not_called()
                    build.assert_not_called()
                    sims.assert_not_called()
                    self.assertTrue(all(not p.exists() for p in staged))


class ReportExitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name)
        self.summary = self.job / "game-report/summary.json"
        self.summary.parent.mkdir()
        self.provenance = self.job / "game-provenance.json"
        from datetime import datetime, timezone
        from uuid import uuid4
        from harbor.models.job.result import JobResult, JobStats
        from harbor.models.trial.result import TrialResult
        now = datetime.now(timezone.utc)
        result = JobResult(id=uuid4(), started_at=now, finished_at=now, n_total_trials=1,
                           stats=JobStats(n_completed_trials=1))
        trial = self.job / "room__trial"
        trial.mkdir()
        task = {"path": str(ROOM)}
        native = TrialResult.model_validate(dict(
            task_name=ROOM.name, trial_name=trial.name, trial_uri=trial.as_uri(), task_id=task,
            task_checksum="fixture", agent_info={"name": "oracle", "version": "1"}, finished_at=now,
            config={"job_id": result.id, "task": task, "trial_name": trial.name, "agent": {"name": "oracle"}}))
        (trial / "result.json").write_text(native.model_dump_json())
        self.ok = dict(report_status="complete", complete=True, evidence_complete=True, score_complete=True,
                       expected_trials=1, job_id=str(result.id))
        self.provenance.write_text(json.dumps(dict(self.ok, status="complete")))
        self.summary.write_text(json.dumps(self.ok))
        (self.job / "result.json").write_text(result.model_dump_json())

    def launch(self, *args, record=True, code=0):
        async def plugin():
            if record:
                status.set_report_job(self.job)

        def app():
            asyncio.run(plugin())
            raise SystemExit(code)

        with patch("efe.prepull"), redirect_stderr(io.StringIO()):
            return efe.run(["-c", "prebuilt.json", *args], app=app)

    def test_successful_typer_exit_requires_complete_matching_report(self):
        flag = "--plugin=" + status.PLUGIN
        self.assertEqual(self.launch(flag), 0)
        self.assertEqual(self.launch(flag, record=False), 1)
        for changes in ({"job_id": "other"}, {"report_status": "audit_incomplete"},
                        {"evidence_complete": False}, {"score_complete": False}):
            self.summary.write_text(json.dumps({**self.ok, **changes}))
            self.assertEqual(self.launch("--plugin", status.PLUGIN), 1)
        self.summary.unlink()
        self.assertEqual(self.launch(flag), 1)

    def test_missing_provenance_and_plugin_errors_preserve_native_failures(self):
        flag = "--plugin=" + status.PLUGIN
        for value in ("{", "null", '{"status":"report_error"}', '{"status":"running"}'):
            self.provenance.write_text(value)
            self.assertEqual(self.launch(flag), 1)
        self.provenance.unlink()
        self.assertEqual(self.launch(flag), 1)
        with self.assertRaises(SystemExit) as native:
            self.launch(flag, code=7)
        self.assertEqual(native.exception.code, 7)
        with self.assertRaises(SystemExit) as plain:
            self.launch(record=False)
        self.assertEqual(plain.exception.code, 0)

    def test_harbor_logs_finalizer_failure_and_wrapper_still_exits_nonzero(self):
        from harbor.cli.job_plugins import finalize_job_plugins
        from game_harbor import GameRecords
        from unittest.mock import Mock

        native_result = (self.job / "result.json").read_bytes()
        plugin = GameRecords()
        plugin.job, plugin.path = self.job, self.provenance
        plugin.provenance = {"status": "running"}
        plugin.capture = Mock()
        plugin.capture.finish.return_value = {}

        async def simulate_finalization():
            status.set_report_job(self.job)
            # Harbor catches on_job_end errors and returns normally to Typer.
            await finalize_job_plugins([plugin], Mock())

        def app():
            asyncio.run(simulate_finalization())
            raise SystemExit(0)

        with (patch("efe.prepull"), redirect_stderr(io.StringIO()),
              patch("game_harbor.write_harbor_report", side_effect=ValueError("invalid fixture")),
              self.assertLogs("harbor.cli.job_plugins", level="WARNING")):
            code = efe.run(["-c", "prebuilt.json", "--plugin", status.PLUGIN], app=app)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(self.provenance.read_text())["status"], "report_error")
        self.assertEqual((self.job / "result.json").read_bytes(), native_result)

    def test_compatibility_report_only_distinguishes_coverage_and_audit(self):
        incomplete = dict(self.ok, benchmarks={}, report_status="audit_incomplete", evidence_complete=False)
        with (patch.object(sys, "argv", ["run_games.py", "--report-only", str(self.job)]),
              patch("run_games.write_harbor_report", return_value=incomplete), redirect_stdout(io.StringIO())):
            self.assertEqual(run_games.main(), 1)


if __name__ == "__main__":
    unittest.main()
