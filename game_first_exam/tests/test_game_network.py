"""Harbor 0.23 game network invariants. GAME_DOCKER_TESTS=1 runs real containers."""
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from harbor.models.task.config import EnvironmentConfig, NetworkPolicy
from harbor.models.trial.paths import TrialPaths

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import game_docker
from game_preflight import validate_network
from set_agent_egress import HOSTS, SETUP_HOSTS


def policy(hosts=None):
    if hosts is None:
        return NetworkPolicy(network_mode="no-network")
    return NetworkPolicy(network_mode="allowlist", allowed_hosts=hosts)


def environment(root, directory, startup, phase):
    context = root / directory
    context.mkdir(exist_ok=True)
    image = "python:3.12.10-slim-bookworm"
    (context / "Dockerfile").write_text(f"FROM {image}\n")
    paths = TrialPaths(root / "trial")
    paths.mkdir()
    return game_docker.GameDockerEnvironment(
        environment_dir=context, environment_name="game-network-test",
        session_id="game-net-" + uuid.uuid4().hex[:12], trial_paths=paths,
        task_env_config=EnvironmentConfig(docker_image=image, **startup.model_dump()),
        network_policy=startup, phase_network_policies=[phase],
    )


class NetworkTests(unittest.TestCase):
    def test_verifier_never_needs_dynamic_filtering(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            game_docker.GameDockerEnvironment, "_egress_control_kernel_support",
            side_effect=AssertionError("verifier must not probe or use the proxy"),
        ):
            root = Path(tmp)
            env = environment(root, "tests", policy(), policy())
            self.assertEqual(env._docker_compose_paths[-1], game_docker.COMPOSE_NO_NETWORK_PATH)
            self.assertFalse(env.capabilities.dynamic_network_policy)
            for start, phase in [(policy(), policy(HOSTS)), (policy(HOSTS), policy())]:
                with self.assertRaisesRegex(ValueError, "offline"):
                    environment(root, "tests", start, phase)

    def test_preflight_rejects_open_network_at_any_stage(self):
        config = dict(agent=policy(HOSTS).model_dump(), environment=policy(SETUP_HOSTS).model_dump(),
                      verifier=dict(environment_mode="separate", network_mode="no-network",
                                    environment=dict(network_mode="no-network")))
        validate_network(config, "example")
        for stage in [*config.values(), config["verifier"]["environment"]]:
            with patch.dict(stage, network_mode="public"), self.assertRaises(ValueError):
                validate_network(config, "example")

    def test_compose_cannot_opt_out_of_filtering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            context = root / "environment"
            context.mkdir()
            for name in ("main", "sim", "rcb_monitor"):
                for override in ("network_mode: host", "networks: [default]"):
                    (context / "docker-compose.yaml").write_text(f"services:\n  {name}:\n    {override}\n")
                    with self.assertRaisesRegex(ValueError, "network override"):
                        environment(root, "environment", policy(SETUP_HOSTS), policy(HOSTS))

    def test_unsupported_filter_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            game_docker.DockerEnvironment, "_egress_control_kernel_support", return_value=False,
        ), patch.object(game_docker, "_loopback_sidecar", side_effect=RuntimeError("filter failed")):
            with self.assertRaisesRegex(RuntimeError, "filter failed"):
                environment(Path(tmp), "environment", policy(SETUP_HOSTS), policy(HOSTS))


@unittest.skipUnless(os.getenv("GAME_DOCKER_TESTS") == "1", "requires Linux Docker")
class DockerTests(unittest.IsolatedAsyncioTestCase):
    async def test_agent_policy_switch_with_local_http_peer(self):
        # Both phases use the very same peer and DNS. No public network is needed.
        with tempfile.TemporaryDirectory() as tmp:
            startup, phase = policy(["setup.test"]), policy(["agent.test"])
            env = environment(Path(tmp), "environment", startup, phase)
            peer = None
            try:
                await env.start(force_build=False)
                peer = subprocess.check_output([
                    "docker", "run", "--rm", "-d", "--network", env.session_id + "_default",
                    "--network-alias", "setup.test", "--network-alias", "agent.test",
                    "python:3.12.10-slim-bookworm", "python", "-m", "http.server", "8080",
                ], text=True).strip()
                for allowed, denied in [("setup.test", "agent.test"), ("agent.test", "setup.test")]:
                    if allowed == "agent.test":
                        await env.set_network_policy(phase)
                    for host in [allowed, denied]:
                        cmd = ("python -c \"import http.client as h; "
                               f"c=h.HTTPConnection('{host}',8080,timeout=4); "
                               "c.request('GET','/'); print(c.getresponse().status)\"")
                        result = await env.exec(cmd)
                        if host == allowed:
                            self.assertEqual(result.stdout.strip(), "200", result.stderr)
                        else:
                            self.assertNotEqual(result.return_code, 0, host)
            finally:
                if peer:
                    subprocess.run(["docker", "stop", "-t", "1", peer], check=True)
                await env.stop(delete=True)

    async def test_offline_verifier(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = environment(Path(tmp), "tests", policy(), policy())
            try:
                await env.start(force_build=False)
                result = await env.exec("ls /sys/class/net")
                self.assertEqual(result.return_code, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "lo")
            finally:
                await env.stop(delete=True)


if __name__ == "__main__":
    unittest.main()
