"""Restricted evaluation contracts. No network, daemon, credentials or paid models."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.job.config import JobConfig

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from game_docker import GameDockerEnvironment
import game_network as network
import game_offline as offline
import task_conventions as tc

ID = "sha256:" + "a" * 64
ROOM = tc.task_dir("minihack-room-i01-standard")


class RestrictedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.task = network.stage(ROOM, Path(temp.name), "restricted")
        self.config = tc.task_toml(self.task)
        self.compose = (self.task / "environment/docker-compose.yaml").read_text()

    def test_offline_baselines_and_original_unchanged(self):
        for role in ("environment", "verifier"):
            self.assertEqual(self.config[role]["network_mode"], "no-network")
            bad = deepcopy(self.config)
            bad[role]["network_mode"] = "public"
            with self.assertRaises(ValueError):
                network.validate(self.task, bad)
        self.assertEqual(tc.task_toml(ROOM)["agent"]["network_mode"], "public")
        self.assertEqual(self.config["agent"]["allowed_hosts"], ["sim"])

    def test_standard_allowlist_narrows_to_sim_only(self):
        from set_agent_egress import HOSTS
        from efe import _exam_plugins

        for family in ("crossover", "showcase"):
            source = tc.task_dir(f"driftline-{family}-i01-standard")
            original = tc.digest(source)
            self.assertEqual(tc.task_toml(source)["agent"]["allowed_hosts"], HOSTS)
            with tempfile.TemporaryDirectory() as tmp:
                task = network.stage(source, Path(tmp), "restricted")
                config = tc.task_toml(task)
                network.validate(task, config)
                self.assertEqual(config["agent"]["allowed_hosts"], ["sim"])
                self.assertEqual(config["environment"]["network_mode"], "no-network")
                self.assertEqual(config["verifier"]["network_mode"], "no-network")
                self.assertEqual(config["metadata"]["instruction_selection"]["exam_digest"], original)
            self.assertEqual(tc.digest(source), original)
        plugin = "driftline_clock:DriftlineClock"
        self.assertEqual(_exam_plugins([], ["driftline"] * 2), ["--plugin", plugin])
        self.assertEqual(_exam_plugins(["--plugin=" + plugin], ["driftline"]), ["--plugin=" + plugin])
        self.assertEqual(_exam_plugins([], ["minihack"]), [])

    def test_network_overrides_rejected(self):
        for svc, change in [
            ("main", {"networks": ["default"]}), ("main", {"cap_add": ["NET_ADMIN"]}),
            ("sim", {"ports": ["8080:80"]}), ("sim", {"network_mode": "host"}),
            ("sim", {"volumes": ["/var/run/docker.sock:/var/run/docker.sock"]}),
            ("rcb_monitor", {"network_mode": "bridge"}),
        ]:
            data = yaml.safe_load(self.compose)
            data["services"][svc].update(change)
            with self.subTest(svc=svc, change=change), self.assertRaises(ValueError):
                network.validate_compose(yaml.safe_dump(data))
        with self.assertRaises(ValueError):
            network.validate_compose(self.compose.replace("internal: true", "internal: false"))

    def test_backend_stays_private(self):
        data = yaml.safe_load(self.compose)
        data["services"]["sim"]["networks"].append("backend")
        data["networks"]["backend"] = network.PRIVATE
        data["services"]["worker"] = {"networks": ["backend"]}
        network.validate_compose(yaml.safe_dump(data))
        data["services"]["worker"]["networks"].append("default")
        with self.assertRaises(ValueError):
            network.validate_compose(yaml.safe_dump(data))

    def test_job_overrides_blocked(self):
        for kwargs in ({"extra_docker_compose": ["override.yaml"]}, {"force_build": True},
                       {"mounts": [dict(type="bind", source="/tmp", target="/test")]}):
            with self.assertRaises(ValueError):
                network.validate_run(JobConfig(environment=kwargs))
        with self.assertRaises(ValueError):
            network.validate_run(JobConfig(agents=[dict(name="oracle", extra_allowed_hosts=["api.deepseek.com"])]))

    def test_images_and_mounts_checked_offline(self):
        cfg = JobConfig.model_validate_json((ROOT / "configs/harbor/deepseek-harness-native.json").read_bytes())
        with patch("game_offline.image_id", return_value=ID):
            flags = offline.agent_flags(cfg)
            self.assertEqual(flags[:3], ["--ak", "skip_install=true", "--mounts"])
            cfg.agents[0].kwargs["skip_install"] = True
            cfg.environment.mounts = json.loads(flags[-1])
            network.validate_run(cfg)
            with patch("game_offline.docker", return_value="wrong") as run, self.assertRaises(ValueError):
                offline.check_tools(cfg, {ID})
            self.assertIn("--network=none", run.call_args.args)
            self.assertIn("--pull=never", run.call_args.args)
        with patch("game_offline.docker", side_effect=subprocess.CalledProcessError(1, [])) as run:
            with self.assertRaisesRegex(ValueError, "Missing local image"):
                offline.agent_flags(JobConfig(agents=[dict(name="deepseek-harness")]))
            self.assertEqual(run.call_count, 1)

    def test_install_only_never_enables_a_model_or_game_route(self):
        from harbor.models.task.config import NetworkPolicy
        policy = NetworkPolicy(network_mode="no-network")
        with patch.object(DockerEnvironment, "__init__", return_value=None):
            env = object.__new__(GameDockerEnvironment)
            env._network_policy = policy
            env.__init__(auto_mounts=[{"target": "/logs/agent"}], phase_network_policies=[])
        self.assertEqual(env._game_phase, policy)
        self.assertEqual(env._game_phase.allowed_hosts, [])

    def test_no_build_or_pull_in_trial(self):
        env = object.__new__(GameDockerEnvironment)
        env._offline_images = {"main": ID}
        with patch.object(DockerEnvironment, "_run_docker_compose_command") as run:
            for command in ("pull", "build"):
                with self.assertRaises(RuntimeError):
                    asyncio.run(env._run_docker_compose_command([command]))
            run.assert_not_called()

    def test_rendered_network_matches_all_services(self):
        images = {"main": ID, offline.SIDECAR: ID, "sim": ID, "rcb_monitor": ID}
        doc = {"networks": {"default": network.PRIVATE, "model": {}},
               "services": {k: dict(image=v, pull_policy="never") for k, v in images.items()}}
        doc["services"]["main"].update(network_mode="service:" + offline.SIDECAR, cap_drop=["NET_RAW"])
        doc["services"]["rcb_monitor"]["network_mode"] = "none"
        doc["services"][offline.SIDECAR]["networks"] = {"default": None, "model": None}
        doc["services"]["sim"]["networks"] = {"default": None}
        offline.validate_rendered(doc, images, True)
        doc["services"]["sim"]["networks"]["model"] = None
        with self.assertRaises(ValueError):
            offline.validate_rendered(doc, images, True)

    def test_audit_requires_distinct_bridges_and_restoration(self):
        offline_policy = {"network_mode": "no-network", "allowed_hosts": []}
        phase = {"network_mode": "allowlist", "allowed_hosts": ["sim"]}
        def role(names, uid, sequence):
            return {"baseline": "no-network", "policy_sequence": sequence, "bridges": {"default": uid * 64},
                    "services": {k: {"networks": v, "image_id": ID}
                                 for k, v in offline.topology(names, False).items()}}
        evidence = {"agent": role(["sim", "rcb_monitor"], "a", [offline_policy, phase, offline_policy]),
                    "verifier": role([], "b", [offline_policy])}
        self.assertTrue(offline.verify_isolation(self.task, evidence, phase))
        for field, value in (("bridges", {"default": "b" * 64}), ("policy_sequence", [offline_policy, phase])):
            altered = deepcopy(evidence)
            altered["agent"][field] = value
            self.assertFalse(offline.verify_isolation(self.task, altered, phase))
        evidence["agent"]["services"]["sim"]["networks"].append("model")
        self.assertFalse(offline.verify_isolation(self.task, evidence, phase))


if __name__ == "__main__":
    unittest.main()
