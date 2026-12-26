"""Local Harbor configuration resolution without a job, a container or a model."""

import asyncio
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from game_agent_config import agent_identity, resolve_agent_id, validate_game_sources
from game_job_guard import PLUGIN, expect_tasks


class AgentConfigTests(unittest.TestCase):
    def test_untargeted_listing_does_not_import_harbor(self):
        with patch.dict(sys.modules, {"harbor": None}):
            self.assertIsNone(resolve_agent_id(["--job-name", "test"]))

    def test_native_profile_and_cli_precedence(self):
        args = ["-c", str(ROOT / "configs/harbor/deepseek-harness-native.json")]
        self.assertEqual(resolve_agent_id(args), "deepseek-harness")
        self.assertEqual(resolve_agent_id(args + ["--agent=codex", "--ak", "version=1"]), "codex")
        self.assertEqual(resolve_agent_id(["-a", "codex", "-m", "a", "-m", "b"]), "codex")

    def test_custom_agent_and_layered_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            def profile(name, agents):
                path = Path(tmp) / f"{name}.json"
                path.write_text(json.dumps({"schema_version": 2, "agents": agents}))
                return ["-c", str(path)]
            custom = "not_installed.example:MyAgent"
            first = profile("first", [{"name": "codex"}])
            second = profile("second", [{"import_path": custom, "name": "display"}])
            self.assertEqual(resolve_agent_id(first + profile("clear", []) + second), custom)
            self.assertEqual(resolve_agent_id(["--agent-import-path", custom]), custom)
            with self.assertRaisesRegex(ValueError, "one Harbor agent identity"):
                resolve_agent_id(first + second)
            self.assertEqual(resolve_agent_id(first + second + ["-a", "oracle"]), "oracle")

    def test_ambiguous_native_name_and_import_path_are_rejected_before_import(self):
        from game_evidence import agent_identity as recorded_agent
        from harbor.models.trial.config import AgentConfig

        with tempfile.TemporaryDirectory() as tmp, patch("harbor.agents.factory._import_agent_class") as load:
            path = Path(tmp) / "agent.json"
            custom = "not_installed.example:MyAgent"
            for name in ("codex", "oracle", "acp:example"):
                agent = {"import_path": custom, "name": name}
                path.write_text(json.dumps({"schema_version": 2, "agents": [agent]}))
                for resolve in (resolve_agent_id, validate_game_sources):
                    with self.subTest(name=name, resolve=resolve), self.assertRaisesRegex(ValueError, "import_path"):
                        resolve(["-c", str(path)])
                with self.assertRaisesRegex(ValueError, "import_path"):
                    recorded_agent(AgentConfig(**agent))
            self.assertEqual(recorded_agent(AgentConfig(import_path=custom, name="display")), custom)
            self.assertEqual(recorded_agent(AgentConfig(name="acp:example")), "acp:example")
            load.assert_not_called()

    def test_preview_does_not_fetch_profiles_or_disclose_config_errors(self):
        with patch("harbor.cli.config_sources.read_config_source") as read:
            with self.assertRaisesRegex(ValueError, "local"):
                resolve_agent_id(["--config=https://example.org/profile.yaml"])
            read.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp) / "test.env"
            env.write_text("GAME_TEST_SENTINEL=secret_value\n")
            config = Path(tmp) / "bad.yaml"
            config.write_text("agents: [secret_value\n")
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(out), patch.dict(os.environ, GAME_TEST_SENTINEL="keep"):
                with self.assertRaises(ValueError) as error:
                    resolve_agent_id(["-c", str(config), "--env-file", str(env)])
                self.assertEqual(os.environ["GAME_TEST_SENTINEL"], "keep")
            self.assertNotIn("secret_value", out.getvalue() + str(error.exception))


class GameSourceTests(unittest.TestCase):
    def test_native_profile_agent_and_options_survive_preflight(self):
        self.assertEqual(agent_identity(validate_game_sources([])), "oracle")
        args = ["-c", str(ROOT / "configs/harbor/deepseek-harness-native.json"),
                "-a", "custom:Agent", "-m", "model", "--ak", "limit=3",
                "--plugin", "game_harbor:GameRecords", "--extra-instruction", "read me"]
        for option in ("--dry-run", "--print-config"):
            cfg = validate_game_sources([*args, option])
            self.assertEqual(agent_identity(cfg), "custom:Agent")
            self.assertEqual(cfg.agents[0].model_name, "model")
            self.assertEqual(cfg.agents[0].kwargs, {"limit": 3})
            self.assertEqual(cfg.extra_instructions, ["read me"])

    def test_profile_cannot_add_or_clear_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            for layer in ({"tasks": [{"path": "extra"}]}, {"tasks": []},
                          {"datasets": [{"name": "game/extra"}]},
                          {"source_jobs": [{"type": "local", "action": "diff", "path": "other"}]}):
                path.write_text(json.dumps({"schema_version": 2, **layer}))
                with self.subTest(layer=layer), self.assertRaisesRegex(ValueError, "tasks"):
                    validate_game_sources(["-c", str(ROOT / "configs/harbor/oracle.json"),
                                           f"--config={path}", "-a", "codex"])

    def test_native_selectors_are_rejected_without_loading_another_source(self):
        with patch("harbor.cli.config_sources.read_config_source") as read:
            for args in (["-t", "org/task"], ["--dataset=org/games"], ["-p", "extra"],
                         ["--repo", "org/project"], ["--diff", "previous"], ["--official-config"],
                         ["--config=https://example.org/options.json"], ["--task-git-commit", "main"],
                         ["--plugin", PLUGIN], ["--server", "local"], ["--launch"]):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    validate_game_sources(args)
            read.assert_not_called()

    def test_native_job_guard_checks_exact_paths_and_source_labels(self):
        from harbor.cli.job_plugins import attach_job_plugins, finalize_job_plugins, PluginConfig
        from harbor.models.job.config import JobConfig
        from game_network import DOCKER_ENV

        async def attach(tasks, **kwargs):
            kwargs.setdefault("environment", {"import_path": DOCKER_ENV})
            job = SimpleNamespace(job_dir=Path("jobs/test"), config=JobConfig(tasks=tasks, **kwargs))
            return await attach_job_plugins(job, [PluginConfig(import_path=PLUGIN)])

        first = {"path": "prepared/room", "source": "minihack"}
        second = {"path": "prepared/river", "source": "minihack"}
        rows = [first, second]
        with expect_tasks(rows) as state:
            with self.assertRaisesRegex(ValueError, "Docker"):
                asyncio.run(attach(rows, environment={"type": "docker"}))
            for changed in ([first], [first, second, second], [first, first],
                            [first, dict(second, source="other")],
                            [first, dict(second, path="other/river")],
                            [first, {"name": "org/river"}],
                            [first, dict(second, git_url="https://example.org/tasks.git")]):
                with self.subTest(tasks=changed), self.assertRaisesRegex(ValueError, "staged"):
                    asyncio.run(attach(changed))
            with self.assertRaisesRegex(ValueError, "staged"):
                asyncio.run(attach(rows, datasets=[{"path": "extra"}]))
            self.assertIsNone(state.job_dir)
            plugins = asyncio.run(attach(rows))
            self.assertEqual(state.job_dir, Path("jobs/test").absolute())
            self.assertFalse(state.finished)
            asyncio.run(finalize_job_plugins(plugins, None))
            self.assertTrue(state.finished)
        with self.assertRaisesRegex(ValueError, "selection"):
            asyncio.run(attach(rows))
        with expect_tasks([Path("local/room")]) as local:
            asyncio.run(attach([{"path": "local/room"}]))
            self.assertIsNotNone(local.job_dir)


if __name__ == "__main__":
    unittest.main()
