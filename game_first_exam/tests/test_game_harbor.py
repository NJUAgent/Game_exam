"""Native Harbor configuration/lock integration; requires the pinned Harbor package, no Docker or model."""

import asyncio
import contextlib
import hashlib
import io
import json
import os
import shutil
import shlex
import sys
import tarfile
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from harbor.cli.main import app as harbor_app
from harbor.models.job.config import JobConfig
from harbor.publisher.packager import Packager
from typer.testing import CliRunner

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from game_harbor import GameRecords
from game_reports import write_harbor_report
from game_runtime import report_code_metadata, report_scope
from prepare_games import load_suite, prepare, select_tasks
import efe
import run_games


class RTSProgramTests(unittest.TestCase):
    def test_coding_contract(self):
        from game_instructions import declared_for

        _, plans = load_suite("rts-arena")
        self.assertEqual(list(plans), ["rts-arena-duel-i01-standard"])
        exam = next(iter(plans.values()))
        view = exam.interface
        self.assertEqual(view["action_method"], "submit")
        self.assertEqual(view["timing"], "practice-then-evaluate")
        self.assertEqual((view["decision_ticks"], view["match_ticks"]), (20, 15000))
        self.assertFalse(view["images"])
        self.assertTrue(declared_for(exam.config, "coding"))
        for kind in ("direct_llm", "direct_vlm", "cua", "cua_viewer"):
            self.assertFalse(declared_for(exam.config, kind))

    def test_rts_offline_stage(self):
        from game_instructions import target
        from game_network import stage, validate
        from game_preflight import validate_task

        _, plans = load_suite("rts-arena")
        exam = next(iter(plans.values()))
        with tempfile.TemporaryDirectory() as tmp:
            task = stage(exam.path, Path(tmp), "restricted", instruction_target=target("oracle", "coding"))
            actual = validate_task(None, task, prepared=True)
            validate(task, actual.config)
            self.assertEqual(actual.config["agent"]["allowed_hosts"], ["sim"])
            self.assertEqual(actual.config["environment"]["network_mode"], "no-network")
            self.assertEqual(actual.config["verifier"]["network_mode"], "no-network")
            self.assertEqual(actual.config["verifier"]["environment_mode"], "separate")
            self.assertIn("test -f /data/entry.json", actual.config["verifier"]["collect"][-1]["command"])
            self.assertNotIn("program_clock", (task / "instruction.md").read_text())
            with self.assertRaises(ValueError):
                stage(exam.path, Path(tmp) / "public", "public")
            for kind in ("direct_llm", "direct_vlm", "cua", "cua_viewer"):
                with self.subTest(agent_type=kind), self.assertRaises(ValueError):
                    other = stage(exam.path, Path(tmp) / kind, "restricted",
                                  instruction_target=target("oracle", kind))
                    validate_task(None, other, prepared=True)

    def test_registered_clock_once(self):
        clock = "program_clock:ProgramClock"
        self.assertEqual(efe._contract_plugins({"rtsarena"}, []), ["--plugin", clock])
        self.assertEqual(efe._contract_plugins({"rtsarena"}, ["--plugin=" + clock]), ["--plugin=" + clock])
        self.assertEqual(efe._contract_plugins({"minihack"}, []), [])

    def test_rts_monitor_receipt_hook(self):
        from program_clock import ProgramClock

        callbacks = {}
        job = SimpleNamespace(on_agent_started=lambda f: None, on_agent_ended=lambda f: None,
                              on_verification_started=lambda f: callbacks.update(verify=f))
        plugin = ProgramClock()
        asyncio.run(plugin.on_job_start(job))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            trial = root / "test"
            trial.mkdir()
            _, plans = load_suite("rts-arena")
            task = next(iter(plans.values())).path
            config = SimpleNamespace(task=SimpleNamespace(path=task), trials_dir=root, job_id=uuid4())
            event = SimpleNamespace(config=config, trial_name=trial.name, trial_id=uuid4())
            asyncio.run(callbacks["verify"](event))
            self.assertFalse((trial / "rts-monitor.json").exists())
            with patch("program_clock.publish", new_callable=AsyncMock) as publish:
                now = datetime.now(timezone.utc)
                event.result = SimpleNamespace(agent_execution=SimpleNamespace(started_at=now, finished_at=now))
                asyncio.run(plugin.end(event))
                self.assertEqual(publish.await_args.args[2]["trial_id"], str(event.trial_id))

    def test_separate_sim_record(self):
        from benchmark_tools.collection import validate_sim_hook

        _, plans = load_suite("rts-arena")
        exam = next(iter(plans.values()))
        hook = exam.config["verifier"]["collect"][-1]
        validate_sim_hook(exam.path, hook, record="entry.json")
        with self.assertRaises(ValueError):
            validate_sim_hook(exam.path, hook)
        with self.assertRaises(ValueError):
            validate_sim_hook(exam.path, hook, record="../entry.json")


class SharedSimulatorTests(unittest.TestCase):
    def test_suite_and_individual_family_selection(self):
        suite, plans = load_suite("minihack-balrog")
        self.assertEqual(len(plans), 8)
        for row in suite["tasks"]:
            self.assertEqual(select_tasks(suite, families=[row["family"]]), [row])

    def test_shared_sim_recipe_is_pinned_and_built_once(self):
        from shared_sim import prepare_shared_sims, shared_sim
        recipe = b"FROM scratch\n"
        key = hashlib.sha256(b"native\0" + recipe).hexdigest()
        cfg = {"metadata": {"shared_sim_platform": "native"}}
        with tempfile.TemporaryDirectory() as tmp:
            tasks = {}
            for name in ("first", "second"):
                task = Path(tmp) / name
                env = task / "environment"
                (env / "sim").mkdir(parents=True)
                (env / "sim/Dockerfile").write_bytes(recipe)
                (env / "docker-compose.yaml").write_text(
                    f"services:\n  sim:\n    image: local/game-exam-sim:{key}\n    pull_policy: never\n")
                tasks[name] = (task, cfg, {})
            selected = [{"name": name} for name in tasks]
            with patch("shared_sim.subprocess.run") as run:
                run.return_value.returncode = 1
                prepare_shared_sims(tasks, selected)
                self.assertEqual([call.args[0][1] for call in run.call_args_list], ["image", "build"])
                self.assertEqual(run.call_args.kwargs["input"], recipe)
                self.assertNotIn("--platform", run.call_args.args[0])
                run.reset_mock()
                run.return_value.returncode = 0
                prepare_shared_sims(tasks, selected[:1])
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0][1:3], ["image", "inspect"])
            (env / "sim/Dockerfile").write_bytes(recipe + b"# changed")
            with self.assertRaisesRegex(ValueError, "image binding mismatch"):
                shared_sim(task, cfg)


class GameDockerTests(unittest.TestCase):
    def test_agent_log_directory_exists_from_container_creation(self):
        from harbor.environments.docker.docker import DockerEnvironment
        from game_docker import GameDockerEnvironment
        agent = [{"type": "bind", "target": "/logs/agent", "source": "/unused"}]
        verifier = [{"type": "bind", "target": "/logs/verifier", "source": "/unused"}]
        from harbor.models.task.config import NetworkPolicy
        with (patch.object(DockerEnvironment, "__init__", return_value=None) as parent,
              patch.object(DockerEnvironment, "network_policy", NetworkPolicy())):
            GameDockerEnvironment(auto_mounts=agent)
            self.assertEqual(parent.call_args.kwargs["mounts"], [{"type": "volume", "target": "/logs/agent"}])
            GameDockerEnvironment(auto_mounts=verifier)
            self.assertIsNone(parent.call_args.kwargs["mounts"])
            GameDockerEnvironment(auto_mounts=agent, auto_mounting=True)
            self.assertIsNone(parent.call_args.kwargs["mounts"])
            GameDockerEnvironment(auto_mounts=agent, mounts=agent)
            self.assertEqual(parent.call_args.kwargs["mounts"], agent)

    def test_start_requires_main_sample_and_skips_unmonitored_verifier(self):
        from harbor.environments.docker.docker import DockerEnvironment
        from game_docker import GameDockerEnvironment
        from harbor.models.task.config import NetworkPolicy
        env = object.__new__(GameDockerEnvironment)
        env._network_policy = NetworkPolicy()
        env._offline_images = None
        with tempfile.TemporaryDirectory() as tmp, patch.object(DockerEnvironment, "start"):
            env.environment_dir = Path(tmp)
            env.exec = AsyncMock(return_value=SimpleNamespace(return_code=1))
            asyncio.run(env.start(False))
            env.exec.assert_not_called()
            (env.environment_dir / "rcb_monitor").mkdir()
            (env.environment_dir / "rcb_monitor/limits.json").write_text("{}")
            with self.assertRaisesRegex(RuntimeError, "main-container measurement"):
                asyncio.run(env.start(False))
            self.assertIn('"own"', env.exec.call_args.args[0])
            env.exec.return_value = SimpleNamespace(return_code=0)
            asyncio.run(env.start(False))

    def test_only_known_main_directories_skip_stopped_service_probe(self):
        from harbor.environments.docker.docker import DockerEnvironment
        from game_docker import GameDockerEnvironment
        env = object.__new__(GameDockerEnvironment)
        with patch.object(DockerEnvironment, "service_is_dir", return_value=False) as native:
            for path in ("/logs/artifacts", "/app/output/"):
                self.assertTrue(asyncio.run(env.service_is_dir(path)))
            self.assertFalse(asyncio.run(env.service_is_dir("/app/output/", service="sim")))
            self.assertFalse(asyncio.run(env.service_is_dir("/app/other/")))
            self.assertEqual(native.await_count, 2)

    def test_stopped_directory_archive_rejects_wrong_type_links_and_escapes(self):
        from game_docker import _extract_sealed
        def archive(*members):
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode="w") as tar:
                for name, kind in members:
                    entry = tarfile.TarInfo(name)
                    entry.type = kind
                    if entry.issym():
                        entry.linkname = "gen.py"
                    tar.addfile(entry)
            stream.seek(0)
            return stream
        folder = ("output", tarfile.DIRTYPE)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "out"
            _extract_sealed(archive(folder), "output", dest)
            self.assertEqual(list(dest.iterdir()), [])
            _extract_sealed(archive(folder, ("output/gen.py", tarfile.REGTYPE)), "output", dest)
            self.assertTrue((dest / "gen.py").is_file())
            for entries in ((), (("output", tarfile.REGTYPE),), (("output", tarfile.SYMTYPE),),
                            (folder, ("output/link", tarfile.SYMTYPE)),
                            (folder, ("other", tarfile.REGTYPE)),
                            (folder, ("../escape", tarfile.REGTYPE))):
                with self.subTest(entries=entries), self.assertRaises(ValueError):
                    _extract_sealed(archive(*entries), "output", dest)

    def test_docker_selection_keeps_custom_engines(self):
        from game_agent_config import validate_game_sources
        from game_network import DOCKER_ENV, game_environment

        def backend(*args):
            return game_environment(validate_game_sources(list(args)))

        self.assertEqual(backend(), DOCKER_ENV)
        for args in (("-e", "docker"), ("-edocker",), ("--env=docker",),
                     ("--env", "podman", "-edocker"), ("--env=docker", "-e", "docker"),
                     ("--env", "game_docker:DockerEnvironment"),
                     ("--environment-import-path", "harbor.environments.docker.docker:DockerEnvironment")):
            with self.subTest(args=args):
                self.assertEqual(backend(*args), DOCKER_ENV)
        for spec in ("podman", "my_backend:Environment"):
            self.assertEqual(backend("-edocker", "--env", spec), spec)
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "engine.json"
            profile.write_text(json.dumps({"schema_version": 2, "environment": {"type": "podman"}}))
            self.assertEqual(backend("-c", str(profile)), "podman")
            self.assertEqual(backend("-c", str(profile), "--env=docker"), DOCKER_ENV)


class AgentNetworkTests(unittest.TestCase):
    def test_record_only_successful_harbor_phase_switches(self):
        from harbor.environments.docker.docker import DockerEnvironment
        from harbor.models.task.config import NetworkPolicy
        from harbor.trial.network_policy import add_inference_hosts
        from game_docker import GameDockerEnvironment
        from game_network import phase_records, model_hosts

        job = Path("/tmp").resolve()
        records = {}
        token = phase_records.set((job, records))
        self.addCleanup(phase_records.reset, token)
        baseline = NetworkPolicy(network_mode="public")
        restricted = NetworkPolicy(network_mode="allowlist", allowed_hosts=["sim"])
        active = add_inference_hosts(restricted, ["api.openai.com"])
        env = object.__new__(GameDockerEnvironment)
        env.trial_paths = SimpleNamespace(trial_dir=job / "trial")
        env._game_role = "agent"
        env._game_phase = active
        env._network_policy = baseline
        env._offline_images = None
        env.environment_dir = job / "empty"
        with patch.object(DockerEnvironment, "start"):
            asyncio.run(env.start(False))
        self.assertEqual(records, {})
        with (patch.object(DockerEnvironment, "validate_network_policy_support"),
              patch.object(DockerEnvironment, "capabilities", SimpleNamespace(dynamic_network_policy=True)),
              patch.object(DockerEnvironment, "_apply_network_policy") as apply):
            apply.side_effect = RuntimeError("not switched")
            with self.assertRaisesRegex(RuntimeError, "not switched"):
                asyncio.run(env.set_network_policy(active))
            self.assertEqual(records, {})
            apply.side_effect = None
            asyncio.run(env.set_network_policy(active))
            asyncio.run(env.set_network_policy(baseline))
        self.assertEqual(records["trial"]["agent"], active.model_dump(mode="json"))
        self.assertEqual(model_hosts(records, 1), ["api.openai.com"])
        self.assertIsNone(model_hosts(records, 2))
        env._game_phase = baseline
        env.trial_paths.trial_dir = job / "other-job" / "same-name"
        env._record_phase()
        self.assertNotIn("same-name", records)
        env.trial_paths.trial_dir = job / "public"
        with patch.object(DockerEnvironment, "start"):
            asyncio.run(env.start(False))
        self.assertIsNone(model_hosts(records, 2))

    def test_switch_priority(self):
        import efe
        with patch.dict(os.environ, {"GAME_NETWORK": "public"}):
            self.assertEqual(efe._network_option([])[1], "public")
            self.assertEqual(efe._network_option(["--game-network=restricted"])[1], "restricted")
            with self.assertRaises(ValueError):
                efe._network_option(["--game-network", "typo"])
            with self.assertRaises(ValueError):
                efe._network_option(["--game-network=public", "--game-network=restricted"])
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(efe._network_option([])[1], "restricted")

    def test_native_profiles_limit_model_hosts(self):
        import game_network
        explicit_hosts = {"codex-deepseek", "claude-deepseek"}
        for path in (ROOT / "configs/harbor").glob("*.json"):
            cfg = JobConfig.model_validate_json(path.read_text())
            expected = ["api.deepseek.com"] if path.stem in explicit_hosts else []
            self.assertEqual(cfg.agents[0].extra_allowed_hosts, expected)
            game_network.validate_run(cfg)

    def test_installed_agents_follow_harbor_inference_without_opening_verifier(self):
        from harbor.agents.factory import AgentFactory
        from harbor.models.task.task import Task
        from harbor.models.trial.config import TrialConfig
        from harbor.trial.trial import Trial
        import game_network
        import task_conventions as tc

        keys = {"OPENAI_API_KEY": "offline", "DEEPSEEK_API_KEY": "offline",
                "LITELLM_LOCAL_MODEL_COST_MAP": "True"}
        with (tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, keys, clear=True),
              patch("socket.socket.connect", side_effect=AssertionError("offline"))):
            path = game_network.stage(tc.task_dir("minihack-room-i01-standard"), Path(tmp), "restricted")
            task = Task(path)
            for profile in ("cua", "direct-llm", "direct-vlm", "deepseek-harness-native"):
                file = ROOT / f"configs/harbor/{profile}.json"
                cfg = JobConfig.model_validate_json(file.read_text()).agents[0]
                cases = [(cfg.model_name, "api.deepseek.com")]
                if profile != "deepseek-harness-native":
                    cases.append(("openai/gpt-4o-mini", "api.openai.com"))
                for model, expected in cases:
                    with self.subTest(profile=profile, model=model):
                        cfg.model_name = model
                        agent = AgentFactory.create_agent_from_config(cfg, logs_dir=Path(tmp))
                        trial = SimpleNamespace(config=TrialConfig(task={"path": path}, agent=cfg),
                                                task=task, agent=agent, user_agent=None)
                        plan = Trial._network_plan(trial, dynamic_network_policy=True)
                        self.assertEqual(game_network.inferred_model_host(cfg), expected)
                        self.assertEqual(set(plan.agent_phase.allowed_hosts), {"sim", expected})
                        self.assertEqual(plan.verifier_phase.network_mode.value, "no-network")

    def test_stale_model_host_rejected_before_staging(self):
        import game_network
        from game_agent_config import validate_game_sources
        args = ["-c", str(ROOT / "configs/harbor/direct-llm.json"), "--allow-agent-host", "api.openai.com"]
        with patch.dict(os.environ, {"LITELLM_LOCAL_MODEL_COST_MAP": "True"}, clear=True):
            with self.assertRaisesRegex(ValueError, "model endpoint"):
                validate_game_sources(args, restricted_launch=True)
            cfg = validate_game_sources(args)
            cfg.agents[0].model_name = "openai/gpt-4.1-mini"
            game_network.validate_run(cfg, resolve_connections=True)
            cfg.agents[0].base_url = "https://example.org/v1"
            with self.assertRaisesRegex(ValueError, "model endpoint"):
                game_network.validate_run(cfg)

    def test_native_agent_routes_take_precedence_over_model_names(self):
        from game_agent_config import validate_game_sources
        with (tempfile.TemporaryDirectory() as tmp, patch("socket.socket.connect", side_effect=AssertionError),
              patch.dict(os.environ, {"LITELLM_LOCAL_MODEL_COST_MAP": "True"}, clear=True)):
            env = Path(tmp) / "route.env"
            env.write_text("ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic\n")
            for name, prefix in (("claude", "anthropic"), ("codex", "openai")):
                source = ROOT / f"configs/harbor/{name}-deepseek.json"
                config = json.loads(source.read_text())
                config["agents"][0]["model_name"] = f"{prefix}/deepseek-flash"
                profile = Path(tmp) / f"{name}.json"
                profile.write_text(json.dumps(config))
                args = ["-c", str(profile), "--env-file", str(env)]
                validate_game_sources(args, restricted_launch=True)
                self.assertNotIn("ANTHROPIC_BASE_URL", os.environ)
            env.write_text("ANTHROPIC_BASE_URL=https://api.anthropic.com\n")
            with self.assertRaisesRegex(ValueError, "model endpoint"):
                validate_game_sources(["-c", str(Path(tmp) / "claude.json"), "--env-file", str(env)],
                                      restricted_launch=True)

    def test_merged_overrides_cannot_reopen_network(self):
        import game_network
        cfg = JobConfig()
        for hosts in [["github.com"], ["*.openai.com"], ["1.1.1.1"],
                      ["api.openai.com", "api.deepseek.com"]]:
            cfg.agents[0].extra_allowed_hosts = hosts
            with self.assertRaises(ValueError):
                asyncio.run(game_network.AgentNetwork().on_job_start(SimpleNamespace(config=cfg)))
        cfg.agents[0].extra_allowed_hosts = []
        cfg.environment.extra_allowed_hosts = ["pypi.org"]
        with self.assertRaises(ValueError):
            game_network.validate_run(cfg)

    def test_effective_network_policy_including_inferred_hosts(self):
        from harbor.environments.docker.docker import DockerEnvironment
        from harbor.models.task.config import NetworkPolicy
        from game_docker import GameDockerEnvironment
        import game_network
        cfg = JobConfig()
        cfg.verifier.extra_allowed_hosts = ["api.deepseek.com"]
        with self.assertRaises(ValueError):
            game_network.validate_run(cfg)
        env = object.__new__(GameDockerEnvironment)
        with patch.object(DockerEnvironment, "validate_network_policy_support"):
            def check(hosts):
                env.validate_network_policy_support(NetworkPolicy(network_mode="allowlist", allowed_hosts=hosts))
            check(["sim"])
            check(["sim", "api.deepseek.com"])
            for hosts in (["example.com"], ["sim", "api.deepseek.com", "api.openai.com"]):
                with self.assertRaises(ValueError):
                    check(hosts)

    def test_local_state_permission_is_independent_of_network_access(self):
        import game_network
        import task_conventions as tc

        for bench, name in [("minihack", "minihack-room-i01-privileged"),
                            ("minihack", "minihack-room-i01-standard"),
                            ("crafter", "crafter-survival-i01-realtime")]:
            source = ROOT / "game_first_exam/tasks" / bench / name
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                task = game_network.stage(source, Path(tmp) / "restricted", "restricted")
                text = (task / "instruction.md").read_text()
                policy = tc.external_paragraph(text)
                self.assertIn("Do not browse the web", policy)
                self.assertIn("reference trajectories", policy)
                self.assertNotIn("Network access is open", text)
                self.assertEqual(tc.digest(task), (task / "DIGEST").read_text().strip())
                if tc.mode_of(source) == "privileged":
                    self.assertEqual(tc.task_toml(task)["agent"]["network_mode"], "no-network")
                    self.assertIn("local simulator state", policy)
                    self.assertIn("private verifier data", policy)
                    self.assertNotIn("hidden state", text)
                    public = game_network.stage(source, Path(tmp) / "public", "public")
                    original = (public / "instruction.md").read_text()
                    self.assertEqual(original, (source / "instruction.md").read_text())
                    self.assertIn("Network access is open", original)
                    for instruction in (text, original):
                        for api in ("session.env", "session.reset()", "session.status()", "session.replay("):
                            self.assertIn(api, instruction)
                else:
                    self.assertIn("hidden state", policy)
                    self.assertNotIn("local simulator state", policy)

    def test_task_policies_and_compose_bypass(self):
        import game_network
        import task_conventions as tc
        for mode, hosts in [("standard", ["sim"]), ("privileged", None)]:
            task = tc.task_dir(f"minihack-room-i01-{mode}")
            source = task
            before = tc.digest(source)
            tmpdir = tempfile.TemporaryDirectory()
            self.addCleanup(tmpdir.cleanup)
            task = game_network.stage(source, Path(tmpdir.name) / "restricted", "restricted")
            public = game_network.stage(source, Path(tmpdir.name) / "public", "public")
            self.assertEqual(tc.digest(public), before)
            self.assertEqual(tc.digest(source), before)
            self.assertIn("Work offline", (task / "instruction.md").read_text())
            self.assertNotIn("Installing packages is not cheating", (task / "instruction.md").read_text())
            self.assertEqual(tc.digest(task), (task / "DIGEST").read_text().strip())
            config = tc.task_toml(task)
            game_network.validate(task, config)
            self.assertEqual(config["agent"].get("allowed_hosts"), hosts)
            for bad in [dict(agent={"network_mode": "public"}), dict(steps=[{"agent": {}}]),
                        dict(agent={"network_mode": "allowlist", "allowed_hosts": ["sim", "pypi.org"]})]:
                with self.assertRaises(ValueError):
                    game_network.validate(task, {**config, **bad})
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / task.name
                shutil.copytree(task, copy)
                compose = copy / "environment/docker-compose.yaml"
                compose.write_text(compose.read_text().replace("  main:\n", "  main:\n    networks: [default]\n"))
                with self.assertRaises(ValueError):
                    game_network.validate(copy, config)


class GameSelection(unittest.TestCase):
    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-only-no-network"})
    def test_builtin_deepseek_uses_native_agent(self):
        from harbor.agents.factory import AgentFactory
        from harbor.agents.installed.deepseek_harness import DeepSeekHarness
        cfg = JobConfig.model_validate_json((ROOT / "configs/harbor/deepseek-harness-native.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            agent = AgentFactory.create_agent_from_config(cfg.agents[0], logs_dir=Path(tmp))
            self.assertIs(type(agent), DeepSeekHarness)
            self.assertEqual(agent.options.max_tokens, 40000)
            self.assertTrue(agent.options.disable_web_search)
            self.assertEqual(agent.options.reasoning_effort, "high")
            self.assertEqual(agent._version, "0.3.0-rc.4")

    def test_native_prebuilt_reuses_the_builtin_agent_and_readonly_image(self):
        from prepare_dsh_image import prebuilt_config
        image_id = "sha256:" + "c" * 64
        cfg = JobConfig.model_validate(prebuilt_config(image_id))
        self.assertEqual(cfg.agents[0].name, "deepseek-harness")
        self.assertTrue(cfg.agents[0].kwargs["skip_install"])
        self.assertEqual(cfg.agents[0].kwargs["max_tokens"], 40000)
        self.assertEqual({m["target"] for m in cfg.environment.mounts},
                         {"/opt/game-exam-dsh", "/root/.local/node/bin"})
        self.assertTrue(all(m["read_only"] and m["source"] == image_id for m in cfg.environment.mounts))

    def test_prebuilt_dsh_rejects_mutable_image_references(self):
        from prepare_dsh_image import prebuilt_config
        for value in ("game-exam/dsh:latest", "sha256:abc", "/host/tools"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                prebuilt_config(value)

    def test_prepared_dsh_preserves_harbor_options(self):
        from prepare_dsh_image import prebuilt_config
        profile = json.loads((ROOT / "configs/harbor/deepseek-harness-native.json").read_text())
        agent = prebuilt_config("sha256:" + "a" * 64)["agents"][0]
        original = profile["agents"][0]
        self.assertEqual(agent["name"], original["name"])
        self.assertEqual(agent["model_name"], original["model_name"])
        self.assertEqual(agent["kwargs"], {**original["kwargs"], "skip_install": True})
        self.assertNotIn("env", agent)

    def test_game_only_default_and_all_selection_never_launches(self):
        import task_conventions as tc
        expected_standard = {task.name for task in tc.iter_tasks() if tc.mode_of(task) == 'standard'}
        for flags, expected in ((["--list", "--standard"], 30),
                                (["--all", "--standard", "--list"], len(expected_standard))):
            with self.subTest(flags=flags), contextlib.redirect_stdout(io.StringIO()) as output, \
                    patch("efe.harbor") as launch, patch("efe.prepull") as pull:
                self.assertEqual(efe.run(flags), 0)
            names = output.getvalue().splitlines()
            self.assertEqual(len(names), expected)
            self.assertTrue(set(names) <= expected_standard)
            if '--all' in flags:
                self.assertEqual(set(names), expected_standard)
            launch.assert_not_called()
            pull.assert_not_called()

    def test_checkout_discovery_works_without_upstream_task_tree(self):
        self.assertTrue(efe.is_tree(ROOT))
        self.assertFalse((ROOT / "tasks").exists())
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(efe.is_tree(Path(tmp)))


    def test_legacy_entry_passes_other_native_agents_without_codex_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv = [
                "run_games.py",
                "--suite",
                "minihack",
                "--family",
                "room",
                "--mode",
                "standard",
                "--agent",
                "claude-code",
                "--model",
                "anthropic/test-model",
                "--ak",
                "max_turns=3",
                "--jobs-dir",
                tmp,
                "--name",
                "claude-config",
            ]
            with patch.object(sys, "argv", argv), patch("run_games.subprocess.run") as launch:
                launch.return_value.returncode = 7
                self.assertEqual(run_games.main(), 7)
            command = launch.call_args.args[0]
            self.assertIn("--standard", command)
            native = self.native_config(["-c", command[command.index("-c") + 1], "--ak", "max_turns=3"])
            self.assertEqual(native.agents[0].name, "claude-code")
            self.assertEqual(native.agents[0].model_name, "anthropic/test-model")
            self.assertEqual(native.agents[0].kwargs, {"max_turns": 3})

    def test_legacy_entry_rejects_unimplemented_mode_before_launch(self):
        with (
            patch.object(sys, "argv", ["run_games.py", "--suite", "minihack", "--mode", "realtime"]),
            patch("run_games.subprocess.run") as launch,
            self.assertRaises(SystemExit) as error,
        ):
            run_games.main()
        self.assertEqual(error.exception.code, 2)
        launch.assert_not_called()

    def test_shared_filters_and_listing_do_not_prepare_or_run(self):
        output = io.StringIO()
        with (
            contextlib.redirect_stdout(output),
            patch("efe.prepull") as pull,
            patch("prepare_games.prepare") as stage,
            patch("efe.harbor") as launch,
        ):
            code = efe.run(
                [
                    "--game-suite=minihack-balrog",
                    "--benchmark",
                    "MiniHack",
                    "--standard",
                    "-p",
                    str(ROOT / "game_first_exam/tasks/minihack"),
                    "-i",
                    "minihack-quest-*",
                    "-x",
                    "*-medium-*",
                    "-l",
                    "1",
                    "--list",
                ]
            )
        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue().strip(), "minihack-quest-easy-i01-standard")
        pull.assert_not_called()
        stage.assert_not_called()
        launch.assert_not_called()

    def test_empty_conflicting_and_unknown_game_selection_fail_closed(self):
        for flags in (
            ["--all"],
            ["--core"],
            ["--family", "missing"],
            ["--realtime"],
            ["-i", "robotwin*"],
            ["--game-suite", "core"],
        ):
            with self.subTest(flags=flags), patch("efe.harbor") as launch:
                self.assertEqual(efe.run(["--game-suite", "minihack-balrog", "--list", *flags]), 2)
                launch.assert_not_called()

    def native_config(self, argv):
        app = getattr(harbor_app, "__wrapped_app__", harbor_app)
        result = CliRunner().invoke(app, ["run", *argv, "--print-config"])
        self.assertEqual(result.exit_code, 0, result.output)
        return JobConfig.model_validate_json(result.stdout)

    def test_unified_selection_passes_profiles_to_native_harbor(self):
        env = {"DEEPSEEK_API_KEY": "test-only-no-network", "LITELLM_LOCAL_MODEL_COST_MAP": "True"}
        for profile in ("oracle", "nop", "codex-deepseek", "deepseek-harness-native"):
            profile_path = ROOT / "configs/harbor" / f"{profile}.json"

            def stage(suite, plans, selected, output, **kwargs):
                return prepare(suite, plans, selected, Path(tmp) / "tasks.json", **kwargs)

            with (
                self.subTest(profile=profile),
                tempfile.TemporaryDirectory() as tmp,
                patch.dict(os.environ, env, clear=True),
                patch("socket.socket.connect", side_effect=AssertionError("offline")),
                patch("efe.prepull", return_value=[]),
                patch("game_offline.image_id", return_value="sha256:" + "a" * 64),
                patch("prepare_games.files_image.build"),
                patch("prepare_games.prepare", side_effect=stage),
                patch("efe.harbor", side_effect=lambda argv, app: self.native_config(argv[1:])),
            ):
                resolved = efe.run(["--game-suite", "minihack", "--standard", "--family", "room", "-c", str(profile_path)])
                self.assertIsInstance(resolved, JobConfig)
                expected = JobConfig.model_validate_json(profile_path.read_text())
                if profile in ("codex-deepseek", "deepseek-harness-native"):
                    expected.agents[0].kwargs["skip_install"] = True
                self.assertEqual(resolved.agents, expected.agents)
                self.assertEqual([t.path.name for t in resolved.tasks], ["minihack-room-i01-standard"])
                self.assertEqual(resolved.n_concurrent_trials, 1)
                self.assertEqual(resolved.retry.max_retries, 0)

    def test_native_agent_flag_replaces_policy_and_profiles_append(self):
        profile = str(ROOT / "configs/harbor/codex-deepseek.json")
        cfg = self.native_config(["-c", profile, "-a", "codex", "-m", "replacement-model"])
        self.assertEqual(cfg.agents[0].model_name, "replacement-model")
        self.assertNotIn("web_search", cfg.agents[0].kwargs)
        doubled = self.native_config(["-c", profile, "-c", str(ROOT / "configs/harbor/oracle.json")])
        self.assertEqual(len(doubled.agents), 2)

    def test_game_selection_blocks_ignored_model_override_before_docker(self):
        profile = str(ROOT / "configs/harbor/deepseek-harness-native.json")
        cfg = self.native_config(["-c", profile, "-m", "ignored-model"])
        self.assertNotEqual(cfg.agents[0].model_name, "ignored-model")
        for flags in (["-m", "ignored-model"], ["--model=ignored-model"]):
            with self.subTest(flags=flags), patch("efe.prepull") as prepull, patch("efe.harbor") as launch:
                self.assertEqual(efe.run(["--game-suite", "minihack", "--family", "room",
                                          "--standard", "-c", profile, *flags]), 2)
                prepull.assert_not_called()
                launch.assert_not_called()
        efe._validate_game_agent_flags(["--agent=codex", "--model=test"])
        efe._validate_game_agent_flags(["-a", "agent:Custom", "-m", "test"])

    def test_plain_native_source_is_still_passed_through(self):
        argv = ["-c", "own-job.json", "--print-config"]
        with patch("efe.prepull"), patch("efe.harbor", return_value=0) as launch:
            self.assertEqual(efe.run(argv), 0)
        launch.assert_called_once_with(["run", *argv], None)

    def test_legacy_model_override_preserves_native_tool_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv = [
                "run_games.py",
                "--suite",
                "minihack",
                "--family",
                "room",
                "--agent",
                "codex",
                "--model",
                "replacement-model",
                "--agent-version",
                "0.167.1",
                "--name",
                "compat",
                "--jobs-dir",
                tmp,
            ]
            with patch.object(sys, "argv", argv), patch("run_games.subprocess.run") as launch:
                launch.return_value.returncode = 7  # Stop at dispatch; never call a paid model in this test.
                self.assertEqual(run_games.main(), 7)
            command = launch.call_args.args[0]
            self.assertIn("--game-suite", command)
            self.assertNotIn("-a", command)
            cfg = self.native_config(["-c", command[command.index("-c") + 1]])
            self.assertEqual(cfg.agents[0].model_name, "replacement-model")
            baseline = JobConfig.model_validate_json((ROOT / "configs/harbor/codex-deepseek.json").read_text())
            self.assertEqual(cfg.agents[0].kwargs, baseline.agents[0].kwargs)


class HarborIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.suite, self.plans = load_suite("minihack")
        self.selected = [row for row in select_tasks(self.suite, families=["room"]) if row["name"].endswith("-standard")]
        with patch("prepare_games.files_image.build"):
            self.config_path = prepare(self.suite, self.plans, self.selected, self.root / "run.json")
        self.config = JobConfig.model_validate_json(self.config_path.read_text())
        self.config.agents[0].name = "oracle"
        self.job = self.root / "job"
        self.job.mkdir()
        self.task = self.config.tasks[0].path
        self.digest = "sha256:" + Packager.compute_content_hash(self.task)[0]
        self.task_lock = {"name": self.task.name, "type": "local", "path": str(self.task), "digest": self.digest}
        self.trial_lock = {"task": self.task_lock, "agent": {"name": "oracle", "model_name": None},
                           "environment": self.config.environment.model_dump(mode="json"),
                           "verifier": {"environment_mode": "separate"}}
        self.save_job_lock()
        (self.job / "config.json").write_text(self.config.model_dump_json())
        from harbor.models.job.result import JobResult, JobStats
        self.job_id = uuid4()
        now = datetime.now(timezone.utc)
        result = JobResult(id=self.job_id, started_at=now, finished_at=now, n_total_trials=1,
                           stats=JobStats(n_completed_trials=1))
        (self.job / "result.json").write_text(result.model_dump_json())
        self.save_provenance()

    def tearDown(self):
        self.tmp.cleanup()

    def save_provenance(self, benchmark="minihack"):
        from game_evidence import PROVENANCE_SCHEMA, agent_identity, delivery_record
        from task_conventions import task_toml
        config = JobConfig.model_validate_json((self.job / "config.json").read_text())
        task = config.tasks[0].path
        from game_offline import topology
        offline = {"network_mode": "no-network", "allowed_hosts": []}
        phase = {"network_mode": "allowlist", "allowed_hosts": ["sim"]}

        def evidence(names, uid, sequence):
            return {"bridges": {"default": uid * 64}, "policy_sequence": sequence, "baseline": "no-network",
                    "services": {k: {"image_id": "sha256:" + uid * 64, "networks": v}
                                 for k, v in topology(names, False).items()}}

        scope = report_scope([benchmark], agent_identity(config.agents[0]))
        (self.job / "game-provenance.json").write_text(json.dumps({
            "schema": PROVENANCE_SCHEMA,
            "runtime": {"game_network": "restricted", "agent_extra_allowed_hosts": [],
                        "network_policies": {"room__trial": {
                            "agent": phase, "verifier": offline,
                            "isolation": {"agent": evidence(["sim", "rcb_monitor"], "a", [offline, phase, offline]),
                                          "verifier": evidence([], "b", [offline])},
                        }}},
            "report_scope": scope,
            "report_code_sha256": report_code_metadata(scope),
            "instructions": {task.name: delivery_record(task, task_toml(task), config)},
        }))

    def save_job_lock(self):
        from harbor.models.job.lock import JobLock
        lock = JobLock(n_concurrent_trials=self.config.n_concurrent_trials,
                       retry=self.config.retry, trials=[self.trial_lock])
        (self.job / "lock.json").write_text(lock.model_dump_json())

    def add_trial(self, success=1):
        trial = self.job / "room__trial"
        (trial / "artifacts/data").mkdir(parents=True)
        (trial / "artifacts/app/output").mkdir(parents=True)
        (trial / "artifacts/manifest.json").write_text(json.dumps([{
            "service": None, "source": "/app/output/", "destination": "artifacts/app/output",
            "type": "directory", "status": "ok", "exclude": [],
        }]))
        (trial / "lock.json").write_text(json.dumps(self.trial_lock))
        from harbor.models.trial.result import TrialResult
        config = {"task": {"path": str(self.task)}, "trial_name": trial.name, "job_id": self.job_id,
                  "extra_instruction_paths": self.config.extra_instruction_paths,
                  "extra_instructions": self.config.extra_instructions,
                  "agent": self.trial_lock["agent"], "environment": self.trial_lock["environment"]}
        rewards = {"success": success, "steps": 4, "return": float(success), "infra_error": 0,
                   "primary_score": 100 * success, "result_valid": 1, "resource_monitor_missing": 0,
                   "resource_enforced": 1}
        result = TrialResult.model_validate(dict(
            finished_at=datetime.now(timezone.utc),
            task_name=self.task.name, trial_name=trial.name, trial_uri=trial.as_uri(),
            task_id=config["task"], task_checksum="fixture", config=config,
            agent_info={"name": "oracle", "version": "1"}, verifier_environment_mode="separate",
            verifier_result={"rewards": rewards}))
        (trial / "config.json").write_text(result.config.model_dump_json())
        (trial / "result.json").write_text(result.model_dump_json())
        (trial / "verifier").mkdir()
        (trial / "verifier/reward.json").write_text(json.dumps(rewards))
        metrics = {"completion_score": 100 * success}
        (trial / "verifier/metrics.json").write_text(json.dumps({"native_metrics": metrics}))
        from game_runtime import frozen_instance_metadata
        instance = json.loads((self.task / "tests/instance.json").read_text())
        (trial / "artifacts/data/final.json").write_text(json.dumps({
            "metrics": metrics, "instance_sha256": frozen_instance_metadata(instance)["instance_sha256"]}))
        return trial

    def add_rts_trial(self, *, submitted=False):
        from game_instructions import target
        from game_runtime import frozen_instance_metadata
        from program_clock import ProgramClock
        from rcb_monitor import rcb_limits
        suite, plans = load_suite("rts-arena")
        source = prepare(suite, plans, suite["tasks"], self.root / "rts.json",
                         instruction_target=target("oracle", "coding"), build_images=False)
        self.config = JobConfig.model_validate_json(source.read_text())
        self.config.agents[0].name = "oracle"
        self.task = self.config.tasks[0].path
        self.task_lock.update(name=self.task.name, path=str(self.task),
                              digest="sha256:" + Packager.compute_content_hash(self.task)[0])
        self.save_job_lock()
        (self.job / "config.json").write_text(self.config.model_dump_json())
        trial = self.add_trial(success=int(submitted))
        instance = json.loads((self.task / "tests/instance.json").read_bytes())
        digest = frozen_instance_metadata(instance)["instance_sha256"]
        source = "export function decide(){return []}" if submitted else ""
        sha = hashlib.sha256(source.encode()).hexdigest() if submitted else None
        result = json.loads((trial / "result.json").read_text())
        clock = dict(trial=trial.name, trial_id=result["id"], started=6.001, ended=9.999)
        entry = dict(trial=trial.name, clock=clock, protocol=instance["program_protocol"],
                     instance_sha256=digest, source=source, sha256=sha, sealed=True)
        data = trial / "artifacts/data"
        (data / "entry.json").write_text(json.dumps(entry))
        (data / "final.json").unlink()
        verifier = trial / "verifier"

        def utc(seconds):
            return datetime.fromtimestamp(seconds, timezone.utc).isoformat()

        result.update(started_at=utc(0), finished_at=utc(13),
                      agent_execution=dict(started_at=utc(clock["started"]), finished_at=utc(clock["ended"])),
                      verifier=dict(started_at=utc(12), finished_at=utc(13)))
        samples = [dict(t=t, scope={"processes": n}, containers=[]) for t, n in [(1, 0), (6, 2)]]
        peaks = rcb_limits.peaks(samples)
        rewards = result["verifier_result"]["rewards"]
        score = 8 / 12 if submitted else 0
        rewards.update(steps=12 if submitted else 0, primary_score=score, resource_enforced=0,
                       limits_violation_observed=0, **{"peak_" + k: v for k, v in peaks.items()})
        (trial / "result.json").write_text(json.dumps(result))
        (verifier / "reward.json").write_text(json.dumps(rewards))
        native = {"weighted_win_rate": score}
        (verifier / "final.json").write_text(json.dumps(dict(
            metrics=native, instance_sha256=digest, submission_sha256=sha)))
        (verifier / "metrics.json").write_text(json.dumps(dict(
            native_metrics=native, status="GRADED" if submitted else "NO_ENTRY",
            steps=rewards["steps"], primary_score=score, result_valid=True, infra_error=0)))
        caps = json.loads((self.task / "tests/rcb_limits.json").read_bytes())
        window = dict(started=0.99, ended=11, n_samples=len(samples))
        (verifier / "resource_limits.json").write_text(json.dumps({
            "format": "rcb-monitor/1", "enforced": 0, "record_problems": [], "monitor": window,
            "limits": caps, "peaks": peaks,
            "over_caps": [], "backstop": rcb_limits.backstop([]), "tolerance": 0.05,
        }))
        manifest = trial / "artifacts/manifest.json"
        transfers = json.loads(manifest.read_text())
        transfers.append(dict(service="rcb_monitor", source="/var/rcb-monitor/",
                              destination="artifacts/var/rcb-monitor", type="directory", status="ok", exclude=[]))
        manifest.write_text(json.dumps(transfers))
        monitor = trial / "artifacts/var/rcb-monitor"
        monitor.mkdir(parents=True)
        meta = dict(format="rcb-monitor/1", started=window["started"], enforce=0, tolerance=0.05, limits=caps)
        (monitor / "meta.json").write_text(json.dumps(meta))
        (monitor / "summary.json").write_text(json.dumps({
            **meta, **window, "sealed": True, "scope_seen": True, "peaks": peaks, "violations": [],
        }))
        (monitor / "samples.jsonl").write_text("".join(json.dumps(s) + "\n" for s in samples))
        (monitor / "events.jsonl").write_text('{"event":"start","t":1}\n{"event":"seal","t":11.01}\n')
        config = SimpleNamespace(task=self.config.tasks[0], trials_dir=self.job, job_id=self.job_id)
        event = SimpleNamespace(config=config, trial_name=trial.name, trial_id=result["id"])
        asyncio.run(ProgramClock().bind_monitor(event))
        self.save_provenance("rtsarena")
        path = self.job / "game-provenance.json"
        provenance = json.loads(path.read_text())
        images = json.dumps({"complete": True, "coverage": {trial.name: {"complete": True}}})
        (self.job / "runtime-images.json").write_text(images)
        provenance["runtime_images"] = {"complete": True, "sha256": hashlib.sha256(images.encode()).hexdigest()}
        provenance["runtime"]["resource_enforcement_requested"] = 0
        path.write_text(json.dumps(provenance))
        report = write_harbor_report(self.job)
        self.assertEqual(report["report_status"], "complete")
        provenance["status"] = "complete"
        for key in ("report_status", "score_complete", "evidence_complete"):
            provenance[key] = report[key]
        path.write_text(json.dumps(provenance))
        return trial

    def test_rts_ranking_checks_native_locks_and_missing_submission(self):
        from rts_contest import ranking
        trial = self.add_rts_trial()
        self.assertEqual(ranking([trial]), [
            dict(trial=trial.name, rank=None, status="NO_ENTRY", weighted_win_rate=0)])
        with self.assertRaisesRegex(ValueError, "duplicate trial"):
            ranking([trial, trial])
        (self.task / "instruction.md").write_text("changed after lock")
        with self.assertRaisesRegex(ValueError, "differ from Harbor lock"):
            ranking([trial])

    def assert_rts_audit_rejected(self, trial, reason):
        from rts_contest import pair, ranking
        out = self.root / "contest"
        with self.assertRaisesRegex(ValueError, reason):
            ranking([trial])
        with patch("rts_contest.subprocess.run") as launch:
            with self.assertRaisesRegex(ValueError, reason):
                pair([trial, trial], out, "unused")
            launch.assert_not_called()
        self.assertFalse(out.exists())

    def test_rts_contest_rechecks_monitor_despite_complete_report(self):
        trial = self.add_rts_trial(submitted=True)
        resources = trial / "verifier/resource_limits.json"
        samples = trial / "artifacts/var/rcb-monitor/samples.jsonl"
        for file in (resources, samples, samples.with_name("meta.json"),
                     samples.with_name("summary.json"), samples.with_name("events.jsonl")):
            with self.subTest(missing=file.name):
                original = file.read_bytes()
                file.unlink()
                self.assert_rts_audit_rejected(trial, "resource")
                file.write_bytes(original)
        original = resources.read_bytes()
        limits = json.loads(original)
        for count in (0, 3, True):
            with self.subTest(n_samples=count):
                limits["monitor"]["n_samples"] = count
                resources.write_text(json.dumps(limits))
                self.assert_rts_audit_rejected(trial, "resource")
        resources.write_bytes(original)
        # A missing monitor can leave a valid native score in observation mode.
        path = trial / "result.json"
        result = json.loads(path.read_text())
        rewards = result["verifier_result"]["rewards"]
        rewards["resource_monitor_missing"] = 1
        path.write_text(json.dumps(result))
        (trial / "verifier/reward.json").write_text(json.dumps(rewards))
        self.assert_rts_audit_rejected(trial, "resource_monitor_missing")
        report = write_harbor_report(self.job)
        self.assertEqual(report["report_status"], "audit_incomplete")
        self.assertTrue(report["trials"][0]["score_valid"])
        self.assertEqual(report["trials"][0]["primary_score"], 8 / 12)

    def test_rts_contest_rejects_foreign_samples_with_same_count(self):
        from rts_contest import checked_entries

        trial = self.add_rts_trial(submitted=True)
        self.assertEqual(checked_entries([trial])[0]["trial"], trial.name)
        path = trial / "artifacts/var/rcb-monitor/samples.jsonl"
        original = path.read_bytes()
        first, last = map(json.loads, original.splitlines())
        for times in ((20, 25), (0.5, 6), (1, 11.01), (6, 1), (6, 6), (True, 6), (1, float("nan"))):
            with self.subTest(times=times):
                path.write_text(json.dumps(dict(first, t=times[0])) + "\n" + json.dumps(dict(last, t=times[1])))
                self.assert_rts_audit_rejected(trial, "resource monitor samples")
        # A different run can overlap this one. Even the times and peaks can match.
        path.write_text(json.dumps(dict(first, scope={"processes": 1})) + "\n" + json.dumps(last))
        self.assert_rts_audit_rejected(trial, "resource monitor receipt")
        path.write_bytes(original)
        receipt = trial / "rts-monitor.json"
        binding = json.loads(receipt.read_bytes())
        for field in ("job_id", "trial_id", "trial"):
            with self.subTest(field=field):
                receipt.write_text(json.dumps({**binding, field: "other"}))
                self.assert_rts_audit_rejected(trial, "resource monitor receipt")
        receipt.unlink()
        self.assert_rts_audit_rejected(trial, "resource monitor receipt")

    def test_rts_contest_does_not_backfill_archived_monitor_receipts(self):
        trial = self.add_rts_trial(submitted=True)
        (trial / "rts-monitor.json").unlink()
        entry = trial / "artifacts/data/entry.json"
        data = json.loads(entry.read_bytes())
        del data["clock"]["trial_id"]
        entry.write_text(json.dumps(data))
        self.assert_rts_audit_rejected(trial, "resource monitor receipt")
        # Historical GameRecords did not fingerprint the receipt hook.
        for name in ("game-provenance.json", "game-report/summary.json"):
            path = trial.parent / name
            report = json.loads(path.read_bytes())
            del report["report_code_sha256"]["scripts/program_clock.py"]
            path.write_text(json.dumps(report))
        self.assert_rts_audit_rejected(trial, "resource monitor receipt")
        self.assertFalse((trial / "rts-monitor.json").exists())

    def test_rts_contest_recomputes_verifier_measurements(self):
        from program_clock import monitor_binding

        trial = self.add_rts_trial(submitted=True)
        entry = trial / "artifacts/data/entry.json"
        data = json.loads(entry.read_bytes())
        path = trial / "artifacts/var/rcb-monitor/samples.jsonl"
        first, last = map(json.loads, path.read_bytes().splitlines())
        for sample, reason in [
            (dict(last, t=21), "resource monitor samples"),
            (dict(last, scope={"processes": 3}), "resource monitor measurements"),
            (dict(last, containers=[dict(kind="scope", service="main", memory_gb=2)]),
             "resource monitor measurements"),
        ]:
            with self.subTest(sample=sample):
                path.write_text(json.dumps(first) + "\n" + json.dumps(sample))
                # Simulate a collection that disagrees with the independent verifier.
                binding = monitor_binding(trial, self.job_id, data["clock"]["trial_id"])
                (trial / "rts-monitor.json").write_text(json.dumps(binding))
                self.assert_rts_audit_rejected(trial, reason)
        path.write_text(json.dumps(first) + "\n" + json.dumps(last))
        data["clock"]["started"] += 0.1
        entry.write_text(json.dumps(data))
        self.assert_rts_audit_rejected(trial, "resource monitor clock")

    def test_rts_contest_requires_job_and_trial_audit(self):
        trial = self.add_rts_trial(submitted=True)
        for filename in ("game-provenance.json", "game-report/summary.json"):
            path = self.job / filename
            original = path.read_bytes()
            report = json.loads(original)
            with self.subTest(file=filename):
                report["report_status"] = "audit_incomplete"
                path.write_text(json.dumps(report))
                self.assert_rts_audit_rejected(trial, "GameRecords audit")
                path.write_bytes(original)
        path = self.job / "game-report/summary.json"
        report = json.loads(path.read_text())
        report["trials"][0]["evidence_complete"] = False
        path.write_text(json.dumps(report))
        self.assert_rts_audit_rejected(trial, "trial audit")

    def test_validity_is_independent_of_score(self):
        from harbor.models.trial.result import TrialResult, ExceptionInfo
        from game_reports import summarize_trial
        for success in (0, 1):
            trial = self.add_trial(success)
            path = trial / "result.json"
            result = TrialResult.model_validate_json(path.read_text())
            for exception, expected in (("ApiRateLimitError", False), ("AgentTimeoutError", True),
                                        ("ContextWindowExceededError", True), ("NonZeroAgentExitCodeError", True),
                                        ("UnrecognizedGameFailure", False)):
                with self.subTest(success=success, exception=exception):
                    result.exception_info = ExceptionInfo.from_exception(type(exception, (Exception,), {})())
                    path.write_text(result.model_dump_json())
                    row = summarize_trial(path, require_output=True)
                    self.assertEqual(row["valid"], expected)
                    self.assertEqual(row["native_metrics"]["completion_score"], 100 * success)
            shutil.rmtree(trial)

    def test_step_exception_and_explicit_harbor_policy(self):
        from harbor.models.trial.result import TrialResult, ExceptionInfo, StepResult
        from harbor.models.trial.error_policy import ErrorPolicyOverride
        from game_reports import summarize_trial
        path = self.add_trial() / "result.json"
        result = TrialResult.model_validate_json(path.read_text())
        error = type("ApiRateLimitError", (Exception,), {})()
        for valid in (False, True):
            result.config.override_error_policy = {type(error).__name__: ErrorPolicyOverride(has_valid_reward=valid)}
            info = ExceptionInfo.from_exception(error, override_error_policy=result.config.override_error_policy)
            result.step_results = [StepResult(step_name="agent", exception_info=info)]
            path.write_text(result.model_dump_json())
            self.assertEqual(summarize_trial(path)["valid"], valid)
        result.config.override_error_policy = {}
        path.write_text(result.model_dump_json())
        self.assertFalse(summarize_trial(path)["valid"])

    def test_actual_agent_and_trial_settings_must_match(self):
        trial = self.add_trial()
        for change in ({"agent": {"name": "nop"}}, {"timeout_multiplier": 3},
                       {"override_error_policy": {"ApiRateLimitError": {"has_valid_reward": True}}}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "lock"):
                (trial / "lock.json").write_text(json.dumps({**self.trial_lock, **change}))
                write_harbor_report(self.job)
        (trial / "lock.json").write_text(json.dumps(self.trial_lock))
        path = trial / "result.json"
        raw = json.loads(path.read_text())
        raw["agent_info"]["name"] = "nop"
        path.write_text(json.dumps(raw))
        with self.assertRaisesRegex(ValueError, "agent"):
            write_harbor_report(self.job)

    def test_actual_model_version_and_job_are_bound(self):
        agent = {"name": "codex", "kwargs": {"version": "1"}, "model_name": "openai/gpt-4o"}
        self.trial_lock["agent"] = agent
        self.save_job_lock()
        cfg = self.config.model_dump(mode="json")
        (self.job / "config.json").write_text(json.dumps({**cfg, "agents": [agent]}))
        self.save_provenance()
        path = self.add_trial() / "result.json"
        raw = json.loads(path.read_text())
        model = {"provider": "openai", "name": "gpt-4o"}
        identity = {"name": "codex", "version": "1", "model_info": model}
        for field, replacement in (("version", "2"), ("model_info", {**model, "name": "other"})):
            raw["agent_info"] = {**identity, field: replacement}
            path.write_text(json.dumps(raw))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "identity|version"):
                write_harbor_report(self.job)
        raw["agent_info"] = identity
        path.write_text(json.dumps(raw))
        self.assertTrue(write_harbor_report(self.job)["complete"])
        parent = self.job / "result.json"
        parent.write_text(json.dumps({**json.loads(parent.read_text()), "id": str(uuid4())}))
        with self.assertRaisesRegex(ValueError, "different Harbor job"):
            write_harbor_report(self.job)

    def test_native_completion_is_required_for_replay_and_exit(self):
        from game_run_status import check_report
        trial = self.add_trial() / "result.json"
        job = self.job / "result.json"
        native = json.loads(job.read_text())
        # Keep a previously complete report on disk. The CLI must recheck native evidence.
        write_harbor_report(self.job)
        prov = self.job / "game-provenance.json"
        prov.write_text(json.dumps(dict(json.loads(prov.read_text()), status="complete",
                                        report_status="complete", score_complete=True, evidence_complete=True)))
        summary = self.job / "game-report/summary.json"
        summary.write_text(json.dumps(dict(json.loads(summary.read_text()), report_status="complete",
                                           evidence_complete=True)))
        self.assertEqual(check_report([self.job]), 0)
        cases = [(job, None), (job, {"id": native["id"]}), (job, native | {"finished_at": None}),
                 (job, native | {"n_total_trials": 2}),
                 (trial, json.loads(trial.read_bytes()) | {"finished_at": None})]
        for key, value in (("n_completed_trials", 0), ("n_running_trials", 1), ("n_pending_trials", 1),
                           ("n_cancelled_trials", 1), ("n_retries", 1)):
            cases.append((job, native | {"stats": native["stats"] | {key: value}}))
        for path, replacement in cases:
            with self.subTest(file=path, replacement=replacement), contextlib.redirect_stderr(io.StringIO()):
                original = path.read_bytes()
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_text(json.dumps(replacement))
                    self.assertEqual(check_report([self.job]), 1)
                    with self.assertRaises((OSError, ValueError)):
                        write_harbor_report(self.job)
                finally:
                    path.write_bytes(original)

    def test_reward_disagreement_and_monitor_gaps(self):
        trial = self.add_trial()
        path = trial / "result.json"
        raw = json.loads(path.read_text())
        for field, value in (("primary_score", 0), ("result_valid", 0), ("reward_valid", False)):
            with self.subTest(field=field):
                changed = json.loads(json.dumps(raw))
                target = changed if field == "reward_valid" else changed["verifier_result"]["rewards"]
                target[field] = value
                path.write_text(json.dumps(changed))
                report = write_harbor_report(self.job)
                self.assertEqual(report["valid_trials"], 0)
                self.assertIsNone(report["benchmarks"]["minihack"]["macro_primary_score"])
        rw = raw["verifier_result"]["rewards"]
        rw["resource_monitor_missing"] = 1
        (trial / "verifier/reward.json").write_text(json.dumps(rw))
        path.write_text(json.dumps(raw))
        report = write_harbor_report(self.job)
        self.assertEqual(report["valid_trials"], 1)
        self.assertFalse(report["evidence_complete"])
        self.assertIn("resource_monitor_missing", report["trials"][0]["evidence_gaps"])
        self.assertEqual(report["report_status"], "audit_incomplete")

    def test_agent_termination_and_game_outcome_are_independent(self):
        trial = self.add_trial()
        path = trial / "result.json"
        native = json.loads(path.read_text())
        final = trial / "artifacts/data/final.json"
        final.write_text(json.dumps({**json.loads(final.read_text()), "reason": "success"}))
        row = write_harbor_report(self.job)["trials"][0]
        self.assertIsNone(row["trajectory_complete"])
        self.assertIsNone(row["agent_stop_reason"])
        for complete in (True, False):
            stop = "game_done" if complete else "interrupted"
            native["agent_result"] = {"metadata": {
                "agent_stop_reason": stop, "model_finish_reason": "stop", "trajectory_complete": complete}}
            path.write_text(json.dumps(native))
            row = write_harbor_report(self.job)["trials"][0]
            self.assertEqual(row["primary_score"], 100)
            self.assertEqual((row["terminal_reason"], row["agent_stop_reason"], row["model_finish_reason"]),
                             ("success", stop, "stop"))
            self.assertIs(row["trajectory_complete"], complete)
            self.assertEqual("agent_trajectory_incomplete" in row["evidence_gaps"], not complete)

    def test_network_label_cannot_waive_isolation_evidence(self):
        trial = self.add_trial()
        path = self.job / "game-provenance.json"
        data = json.loads(path.read_text())
        del data["runtime"]["network_policies"][trial.name]["isolation"]
        for label in ("restricted", "public", None):
            if label is None:
                del data["runtime"]["game_network"]
            else:
                data["runtime"]["game_network"] = label
            path.write_text(json.dumps(data))
            row = write_harbor_report(self.job)["trials"][0]
            self.assertIn("network_policy_missing_or_inconsistent", row["evidence_gaps"])
            self.assertEqual(row["primary_score"], 100)

    def test_network_evidence_does_not_change_native_score(self):
        from game_evidence import network_record
        from game_evidence import read_job
        trial = self.add_trial()
        file = self.job / "game-provenance.json"
        meta = json.loads(file.read_text())
        roles = meta["runtime"]["network_policies"][trial.name]
        roles["agent"]["allowed_hosts"].append("api.openai.com")
        # Model access requires the corresponding phase transition and sidecar
        # bridge. Test the attribution of a complete but unexplained grant.
        from game_offline import SIDECAR
        topology = roles["isolation"]["agent"]
        topology["policy_sequence"][1] = roles["agent"]
        topology["bridges"]["model"] = "c" * 64
        topology["services"][SIDECAR]["networks"].append("model")
        file.write_text(json.dumps(meta))
        row = write_harbor_report(self.job)["trials"][0]
        self.assertEqual(row["network"]["inferred_model_hosts"], [])
        self.assertEqual(row["network"]["unknown_model_hosts"], ["api.openai.com"])
        self.assertIn("network_grant_source_unknown", row["evidence_gaps"])
        self.assertEqual(row["primary_score"], 100)
        plan = read_job(self.job)[2][trial.name]
        plan.agent.model_name = "openai/gpt-4o-mini"
        inferred = network_record(plan, roles, inference_host="api.openai.com")
        self.assertEqual(inferred["inferred_model_hosts"], ["api.openai.com"])
        self.assertFalse(inferred["unknown_model_hosts"])
        mismatch = network_record(plan, roles, inference_host="api.deepseek.com")
        self.assertEqual(mismatch["unknown_model_hosts"], ["api.openai.com"])
        plan.agent.extra_allowed_hosts = ["api.openai.com"]
        self.assertEqual(network_record(plan, roles)["explicit_model_hosts"], ["api.openai.com"])
        self.assertEqual(network_record(plan, roles)["inferred_model_hosts"], [])
        plan.agent.extra_allowed_hosts = ["api.deepseek.com"]
        self.assertIsNone(network_record(plan, roles))
        for invalid in ({"agent": roles["agent"]},
                        {**roles, "agent": {"network_mode": "public", "allowed_hosts": []}},
                        {**roles, "agent": {"network_mode": "allowlist", "allowed_hosts": ["sim", "other.org"]}},
                        {**roles, "verifier": roles["agent"]}):
            meta["runtime"]["network_policies"][trial.name] = invalid
            file.write_text(json.dumps(meta))
            summary = write_harbor_report(self.job)
            self.assertTrue(summary["score_complete"])
            self.assertEqual(summary["trials"][0]["primary_score"], 100)
            self.assertIn("network_policy_missing_or_inconsistent", summary["trials"][0]["evidence_gaps"])
        meta["schema"] = "game-provenance/1.1"
        del meta["runtime"]
        file.write_text(json.dumps(meta))
        legacy = write_harbor_report(self.job)
        self.assertTrue(legacy["instructions_complete"])
        self.assertNotIn("network", legacy["trials"][0])

    def test_image_evidence_is_per_trial_and_does_not_change_score(self):
        trial = self.add_trial()
        (trial / "verifier/resource_limits.json").write_text('{"enforced": 1, "monitor": {"n_samples": 1}}')
        file = self.job / "game-provenance.json"
        meta = json.loads(file.read_text())
        for name in ("another_trial", trial.name):
            images = json.dumps({"complete": True, "coverage": {name: {"complete": True}}})
            (self.job / "runtime-images.json").write_text(images)
            meta["runtime_images"] = {"complete": True, "sha256": hashlib.sha256(images.encode()).hexdigest()}
            file.write_text(json.dumps(meta))
            summary = write_harbor_report(self.job)
            self.assertTrue(summary["score_complete"])
            self.assertEqual(summary["evidence_complete"], name == trial.name)
        (self.job / "runtime-images.json").write_text(images + " ")
        self.assertFalse(write_harbor_report(self.job)["evidence_complete"])

    def test_extra_instructions_bind_files_inline_text_and_native_locks(self):
        from harbor.models.job.lock import _build_extra_instruction_locks
        from harbor.models.task.task import Task
        extra = self.root / "extra.md"
        extra.write_bytes(b"First file.\r\n")
        self.config.extra_instruction_paths = [extra]
        self.config.extra_instructions = ["Follow-up instruction."]
        native_locks = _build_extra_instruction_locks(
            self.config.extra_instruction_paths, self.config.extra_instructions)
        self.trial_lock["extra_instructions"] = [item.model_dump(mode="json") for item in native_locks]
        self.save_job_lock()
        (self.job / "config.json").write_text(self.config.model_dump_json())
        self.save_provenance()
        trial = self.add_trial()
        task = Task(self.task, extra_instruction_paths=[extra], extra_instructions=self.config.extra_instructions)
        row, = write_harbor_report(self.job)["trials"]
        self.assertEqual(row["harbor_instruction_sha256"], hashlib.sha256(task.instruction.encode()).hexdigest())
        self.assertNotEqual(row["instruction_sha256"], row["harbor_instruction_sha256"])
        self.assertNotEqual(row["source_instruction_sha256"], row["instruction_sha256"])
        self.assertEqual(row["source_instruction_sha256"], row["default_instruction_sha256"])
        self.assertNotIn("Follow-up instruction.", (self.job / "game-provenance.json").read_text())
        # Equal file bytes do not make two paths interchangeable.
        duplicate = self.root / "other.md"
        duplicate.write_bytes(extra.read_bytes())
        for path in (self.job / "config.json", trial / "config.json", trial / "result.json",
                     trial / "lock.json", self.job / "lock.json"):
            original = json.dumps(json.loads(path.read_text()), ensure_ascii=False)
            self.assertIn(str(extra), original)
            path.write_text(original.replace(str(extra), str(duplicate)))
            with self.subTest(file=path), self.assertRaisesRegex(ValueError, "lock|trial config"):
                write_harbor_report(self.job)
            path.write_text(original)
        for path in (trial / "config.json", trial / "result.json"):
            path.write_text(path.read_text().replace("Follow-up instruction.", "Different."))
        with self.assertRaisesRegex(ValueError, "extra instructions"):
            write_harbor_report(self.job)
        extra.write_text("Changed file.")
        with self.assertRaisesRegex(ValueError, "extra instructions"):
            write_harbor_report(self.job)

    def test_missing_instruction_evidence_and_legacy_exit_status(self):
        from game_reports import main
        trial = self.add_trial()
        (trial / "verifier/resource_limits.json").write_text('{"enforced": 1, "monitor": {"n_samples": 1}}')
        images = json.dumps({"complete": True, "coverage": {trial.name: {"complete": True}}})
        (self.job / "runtime-images.json").write_text(images)
        file = self.job / "game-provenance.json"
        meta = json.loads(file.read_text())
        meta["runtime_images"] = {"complete": True, "sha256": hashlib.sha256(images.encode()).hexdigest()}
        file.write_text(json.dumps(meta))
        with patch.object(sys, "argv", ["game_reports.py", str(self.job)]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(), 0)
            del meta["instructions"]
            file.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError, "instruction evidence"):
                main()
            meta["schema"] = "game-provenance/1.0"
            file.write_text(json.dumps(meta))
            self.assertEqual(main(), 1)
        summary = json.loads((self.job / "game-report/summary.json").read_text())
        self.assertTrue(summary["score_complete"])
        self.assertFalse(summary["instructions_complete"])
        self.assertEqual(summary["report_status"], "audit_incomplete")
        self.assertIn("legacy_instruction_delivery_unverified", summary["trials"][0]["evidence_gaps"])

    def test_custom_agent_import_path_supplies_report_identity(self):
        self.trial_lock["agent"] = {"import_path": "example.test:MyAgent"}
        self.save_job_lock()
        config = self.config.model_dump(mode="json")
        config["agents"] = [self.trial_lock["agent"]]
        (self.job / "config.json").write_text(json.dumps(config))
        self.save_provenance()
        self.assertEqual(write_harbor_report(self.job)["agent"], "example.test:MyAgent")

    def test_prepared_config_is_native_and_does_not_overwrite_task_sources(self):
        self.assertEqual(len(self.config.tasks), 1)
        self.assertEqual(self.config.retry.max_retries, 0)
        self.assertEqual(self.config.n_samples, 1)
        self.assertEqual(self.config.environment.import_path, "game_docker:GameDockerEnvironment")
        self.assertNotEqual(self.task, self.plans[self.task.name][0])
        self.assertEqual(self.digest, (self.task / "DIGEST").read_text().strip())
        with self.assertRaises(ValueError):
            prepare(self.suite, self.plans, self.selected, self.config_path)
        self.assertFalse(list(self.root.rglob("suite-snapshot.json")))

    def test_native_records_are_not_replaced_and_missing_trials_stay_missing(self):
        originals = {name: (self.job / name).read_bytes() for name in ("config.json", "lock.json", "result.json")}
        summary = write_harbor_report(self.job)
        self.assertFalse(summary["complete"])
        self.assertIsNone(summary["benchmarks"]["minihack"]["macro_primary_score"])
        self.add_trial()
        summary = write_harbor_report(self.job)
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["benchmarks"]["minihack"]["macro_primary_score"], 100)
        for name, content in originals.items():
            self.assertEqual((self.job / name).read_bytes(), content)
        self.assertTrue((self.job / "game-report/REPORT.md").is_file())
        self.assertFalse((self.job / "suite-snapshot.json").exists())

    def test_report_uses_session_observations_without_changing_the_frozen_room(self):
        for mode, expected in (("standard", "player-crop-9x9-v1"),
                               ("privileged", "native-full-observation-v1")):
            with self.subTest(mode=mode):
                task = ROOT / "game_first_exam/tasks/minihack" / f"minihack-room-i01-{mode}"
                self.task_lock.update(name=task.name, path=str(task),
                                      digest="sha256:" + Packager.compute_content_hash(task)[0])
                self.config.tasks[0].path = task
                (self.job / "config.json").write_text(self.config.model_dump_json())
                self.save_job_lock()
                self.save_provenance()
                report = write_harbor_report(self.job)
                self.assertEqual(report["tasks"][task.name]["observation_profile"], expected)
                self.assertEqual(report["benchmarks"]["minihack"]["observation_profile"], expected)
                self.assertEqual((task / "tests/instance.json").read_bytes(),
                                 (self.task / "tests/instance.json").read_bytes())

    def test_output_collection_distinguishes_empty_from_lost(self):
        trial = self.add_trial(success=0)
        original = (trial / "result.json").read_bytes()
        manifest = trial / "artifacts/manifest.json"
        entry, = json.loads(manifest.read_text())
        for status in ("ok", "empty"):
            manifest.write_text(json.dumps([dict(entry, status=status)]))
            report = write_harbor_report(self.job)
            self.assertTrue(report["complete"])
            self.assertEqual(report["benchmarks"]["minihack"]["macro_primary_score"], 0)
        for invalid in ([], [entry, entry], [None], [dict(entry, status="failed")],
                        [dict(entry, type="file")], [dict(entry, service="sim")],
                        [dict(entry, destination="../elsewhere")], [dict(entry, exclude=["gen.py"])]):
            with self.subTest(invalid=invalid):
                manifest.write_text(json.dumps(invalid))
                report = write_harbor_report(self.job)
                self.assertFalse(report["complete"])
                self.assertIn("output_transfer_missing_or_invalid", report["trials"][0]["evidence_gaps"])
                self.assertIsNone(report["benchmarks"]["minihack"]["macro_primary_score"])
                self.assertEqual(report["trials"][0]["error_category"], "infrastructure")
        manifest.unlink()
        self.assertFalse(write_harbor_report(self.job)["complete"])
        manifest.write_text("bad json")
        self.assertFalse(write_harbor_report(self.job)["complete"])
        manifest.write_text(json.dumps([entry]))
        output = trial / "artifacts/app/output"
        output.rmdir()
        self.assertFalse(write_harbor_report(self.job)["complete"])
        output.symlink_to(trial / "artifacts/data")
        self.assertFalse(write_harbor_report(self.job)["complete"])
        self.assertEqual(original, (trial / "result.json").read_bytes())

    def test_missing_planned_task_and_mismatched_final_are_rejected(self):
        trial = self.add_trial()
        final = trial / "artifacts/data/final.json"
        final.write_text(json.dumps({**json.loads(final.read_text()), "instance_sha256": "other"}))
        report = write_harbor_report(self.job)
        self.assertEqual(report["report_status"], "score_incomplete")
        self.assertEqual(report["trials"][0]["error_category"], "evidence")
        self.config.tasks.append(self.config.tasks[0])
        (self.job / "config.json").write_text(self.config.model_dump_json())
        with self.assertRaisesRegex(ValueError, "task set"):
            write_harbor_report(self.job)

    def test_changed_task_or_trial_binding_is_rejected(self):
        trial = self.add_trial()
        modified = {**self.trial_lock, "task": {**self.task_lock, "digest": "sha256:" + "0" * 64}}
        (trial / "lock.json").write_text(json.dumps(modified))
        with self.assertRaisesRegex(ValueError, "trial task differs"):
            write_harbor_report(self.job)
        (trial / "lock.json").write_text(json.dumps(self.trial_lock))
        with (self.task / "instruction.md").open("a") as stream:
            stream.write("\nmodified after run\n")
        with self.assertRaisesRegex(ValueError, "contents differ"):
            write_harbor_report(self.job)

    def test_report_scope_must_match_lock_even_with_matching_fingerprints(self):
        self.add_trial()
        path = self.job / "game-provenance.json"
        data = json.loads(path.read_bytes())
        for scope in (report_scope(["crafter"], "oracle"), report_scope(["minihack"], "codex")):
            path.write_text(json.dumps(dict(data, report_scope=scope, report_code_sha256=report_code_metadata(scope))))
            with self.assertRaisesRegex(ValueError, "report scope"):
                write_harbor_report(self.job)
        del data["report_scope"]
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "report scope"):
            write_harbor_report(self.job)
        # Legacy unscoped provenance must still verify the entire frozen fingerprint.
        data.update(schema="game-provenance/1.2", report_code_sha256=report_code_metadata())
        path.write_text(json.dumps(data))
        self.assertTrue(write_harbor_report(self.job)["complete"])
        data["report_code_sha256"]["configs/game_benchmarks.toml"] = "changed"
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "implementation differs"):
            write_harbor_report(self.job)

    def test_duplicates_and_changed_report_code_cannot_rewrite_scores(self):
        trial = self.add_trial()
        shutil.copytree(trial, self.job / "room__second")
        with self.assertRaisesRegex(ValueError, "multiple attempts"):
            write_harbor_report(self.job)
        shutil.rmtree(self.job / "room__second")
        with patch("game_runtime.report_code_metadata", return_value={}):
            with self.assertRaisesRegex(ValueError, "implementation differs"):
                write_harbor_report(self.job)

    def test_plugin_preflight_and_error_status(self):
        (self.job / "game-provenance.json").unlink()
        job = SimpleNamespace(config=self.config, job_dir=self.job)
        plugin = GameRecords()
        with (
            patch("game_harbor.runner_metadata", return_value={"harbor_version": "native", "interaction_policy": {}}),
            patch("game_harbor.RuntimeCapture") as capture,
        ):
            asyncio.run(plugin.on_job_start(job))
            capture.return_value.start.assert_called_once()
            capture.return_value.finish.return_value = {"complete": False}
            with patch("game_harbor.write_harbor_report", side_effect=ValueError("bad evidence")):
                with self.assertRaises(ValueError):
                    asyncio.run(plugin.on_job_end(None))
        saved = json.loads((self.job / "game-provenance.json").read_text())
        self.assertEqual(saved["status"], "report_error")
        self.assertNotIn("harbor_version", saved["runtime"])

    def test_plugin_and_report_require_only_this_jobs_schemas(self):
        import game_registry
        import game_schemas
        # A newly registered benchmark may be unavailable on this machine.
        absent = game_registry.Benchmark("absent", "Absent", "absent", "absent-",
                                         self.root / "absent" / "instance_schema.py", self.root / "absent" / "contract.py")
        (self.job / "game-provenance.json").unlink()
        plugin = GameRecords()
        with (
            patch.dict(game_registry._REGISTRY, {"absent": absent}),
            patch("game_harbor.runner_metadata", return_value={}),
            patch("game_harbor.RuntimeCapture"),
            patch("game_instances.load_schema", wraps=game_schemas.load_schema) as loaded,
        ):
            asyncio.run(plugin.on_job_start(SimpleNamespace(config=self.config, job_dir=self.job)))
            loaded.assert_called_once_with("minihack")
            loaded.reset_mock()
            self.add_trial()
            report = write_harbor_report(self.job)
            loaded.assert_called_once_with("minihack")
            self.assertEqual(report["valid_trials"], 1)

    def test_plugin_rejects_mixed_execution_modes(self):
        alternate = self.config.tasks[0].model_copy(deep=True)
        alternate.path = ROOT / "game_first_exam/tasks/minihack/minihack-room-i01-privileged"
        self.config.tasks.append(alternate)
        job = SimpleNamespace(config=self.config, job_dir=self.job)
        with self.assertRaisesRegex(ValueError, "one execution mode"):
            asyncio.run(GameRecords().on_job_start(job))

    def test_plugin_rejects_multiple_attempt_protocol_before_start(self):
        self.config.n_samples = 2
        job = SimpleNamespace(config=self.config, job_dir=self.job)
        with self.assertRaisesRegex(ValueError, "one agent, one attempt"):
            asyncio.run(GameRecords().on_job_start(job))


if __name__ == "__main__":
    unittest.main()
