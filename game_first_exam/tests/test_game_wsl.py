"""Harbor 0.31 network regression tests. Opt in to a closed Docker test with GAME_DOCKER_TESTS=1."""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from harbor.environments.docker.utils import default_docker_platform

from game_docker import GameDockerEnvironment
from game_offline import SIDECAR, DockerEnvironment, docker, image_id, prepared
from game_wsl import ImagePlan, loopback_policy, prepare_sidecar


class KernelCompatibility(unittest.IsolatedAsyncioTestCase):
    def test_change_is_limited_to_local_destinations(self):
        policy = DockerEnvironment._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH / "bin/network-policy"
        source = policy.read_bytes()
        with self.assertRaises(ValueError):
            loopback_policy(source + b"# unreviewed change")
        modified = loopback_policy(source)
        self.assertNotIn(b"fib daddr", modified)
        for verdict in (b"return", b"accept"):
            modified = modified.replace(
                b'    oifname "lo" ip daddr 127.0.0.0/8 ' + verdict +
                b'\n    oifname "lo" ip6 daddr ::1 ' + verdict,
                b"    fib daddr type local " + verdict)
        self.assertIn(b'oifname != "lo" reject', modified)
        self.assertIn(b'$deny_rules\n    meta mark $GOST_MARK accept', modified)
        self.assertIn(b'if [ ! -s "$ALLOWLIST" ]; then', modified)
        self.assertIn(b"    write_allowlist\n    setup_nftables\n    wait_reload", modified)
        for line in source.splitlines():
            self.assertIn(line, modified.splitlines())

    async def test_stock_kernel_uses_unmodified_harbor_context(self):
        plan = ImagePlan()
        with patch.object(DockerEnvironment, "_egress_control_kernel_support", return_value=True), \
                patch("game_wsl.ensure_docker_image_built", return_value="ref") as build:
            engine = Mock()
            result = await prepare_sidecar("linux/amd64", plan, engine, lambda ref: "stock")
            self.assertEqual(result, "stock")
            self.assertIsNone(plan.checked_wsl_sidecar)
            engine.assert_not_called()
            self.assertEqual(build.call_args.kwargs["docker_build_context"],
                             DockerEnvironment._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH)

    async def test_probe_failures_never_authorize_a_sidecar(self):
        for fail_at in (0, 1):
            plan = ImagePlan()
            error = subprocess.CalledProcessError(1, "docker")
            with patch.object(DockerEnvironment, "_egress_control_kernel_support", return_value=False), \
                    patch("game_wsl.ensure_docker_image_built", return_value="ref") as build:
                engine = Mock(side_effect=[""] * fail_at + [error])
                with self.assertRaises(subprocess.CalledProcessError):
                    await prepare_sidecar("linux/amd64", plan, engine, lambda ref: "id")
                self.assertIsNone(plan.checked_wsl_sidecar)
                self.assertEqual(build.await_count, fail_at)
                for call in engine.call_args_list:
                    args = call.args
                    self.assertEqual(args[args.index("--network") + 1], "none")
                    self.assertNotIn("--privileged", args)

    def test_compatibility_is_bound_to_job_and_image(self):
        plan = ImagePlan(agent={SIDECAR: "id"}, verifier={SIDECAR: "id"})
        with patch.object(DockerEnvironment, "_egress_control_kernel_support", return_value=False):
            token = prepared.set(plan)
            try:
                self.assertFalse(GameDockerEnvironment._egress_control_kernel_support())
                plan.checked_wsl_sidecar = "id"
                self.assertTrue(GameDockerEnvironment._egress_control_kernel_support())
                plan["verifier"][SIDECAR] = "another"
                self.assertFalse(GameDockerEnvironment._egress_control_kernel_support())
            finally:
                prepared.reset(token)
            self.assertFalse(GameDockerEnvironment._egress_control_kernel_support())


@unittest.skipUnless(os.environ.get("GAME_DOCKER_TESTS") == "1", "requires Linux Docker")
class IsolatedEgress(unittest.IsolatedAsyncioTestCase):
    async def test_live_policy_transitions(self):
        """Two reachable HTTP peers on one internal bridge, only sim is permitted during play."""
        plan = ImagePlan()
        image = await prepare_sidecar(await default_docker_platform(), plan, docker, image_id)
        python = ("python:3.12.10-slim-bookworm@sha256:"
                  "fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db")
        network = "exam-probe-" + uuid4().hex
        test = """
import http.client, socket, sys

def fetch(host):
    try:
        conn = http.client.HTTPConnection(host, 8000, timeout=4)
        conn.request("GET", "/")
        return conn.getresponse().status == 200
    except (OSError, http.client.HTTPException):
        return False

mode, other = sys.argv[1:]
assert fetch("sim") == (mode != "deny"), mode
assert fetch(other) == (mode == "control")
try:
    socket.gethostbyname("other")
except socket.gaierror:
    assert mode != "control"
else:
    assert mode == "control"
"""
        with ExitStack() as cleanup:
            docker("network", "create", "--internal", "--opt",
                   "com.docker.network.bridge.gateway_mode_ipv4=isolated", network)
            cleanup.callback(docker, "network", "rm", network)

            def start(*args):
                cid = docker("run", "-d", "--network", network, *args)
                cleanup.callback(docker, "rm", "-f", cid)
                return cid

            for name in ("sim", "other"):
                peer = start("--network-alias", name, python, "python", "-m", "http.server", "8000")
            other = docker("inspect", "--format",
                           "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", peer)
            sidecar = start("--cap-add", "NET_ADMIN", "--entrypoint", "/opt/egress-sidecar/entrypoint.sh",
                            "-e", "EGRESS_CONTROL_INITIAL_NETWORK_MODE=no-network",
                            "-e", "EGRESS_CONTROL_INTERNAL_HOSTS=sim", image)
            docker("exec", sidecar, "sh", "-ec",
                   "until test -f /tmp/harbor-docker-egress-control-sidecar.ready; do sleep 0.2; done")

            def check(mode):
                ns = network if mode == "control" else "container:" + sidecar
                docker("run", "--rm", "--network", ns, "--cap-drop", "ALL", python,
                       "python", "-c", test, mode, other)

            check("control")
            check("deny")
            docker("exec", sidecar, "network-policy", "allow", "sim")
            check("allow")
            docker("exec", sidecar, "network-policy", "deny-all")
            check("deny")


if __name__ == "__main__":
    unittest.main()
