"""Docker networking for the pinned Harbor 0.23 game suites.

Use a static, disconnected Docker namespace for the entire verifier lifetime.
Agent phases still use Harbor's own policy engine and allowlist.
"""
import functools
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

from harbor.environments.docker import COMPOSE_NO_NETWORK_PATH, EGRESS_CONTROL_SIDECAR_CONTEXT_PATH
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.task.config import NetworkMode


@functools.cache
def _loopback_sidecar():
    """Build and test the installed sidecar on kernels without NFT_FIB_INET."""
    with tempfile.TemporaryDirectory(prefix="game-egress-") as tmp:
        ctx = Path(tmp) / "sidecar"
        shutil.copytree(EGRESS_CONTROL_SIDECAR_CONTEXT_PATH, ctx)
        policy = ctx / "bin/network-policy"
        script = policy.read_bytes()
        # Permit only traffic routed over loopback, including the local game
        # client and Docker DNS. Preserve Harbor's transparent proxy and filters.
        for verdict in (b"return", b"accept"):
            rule = b"    fib daddr type local " + verdict + b"\n"
            if script.count(rule) != 1:
                raise RuntimeError("unexpected Harbor network-policy script; require harbor==0.23.0")
            script = script.replace(rule, b'    oifname "lo" ' + verdict + b"\n")
        policy.write_bytes(script)
        digest = hashlib.sha256()
        for file in sorted(ctx.rglob("*")):
            if file.is_file():
                digest.update(file.read_bytes())
        tag = "game-exam-egress:" + digest.hexdigest()[:24]
        iid = Path(tmp) / "image-id"
        subprocess.run(["docker", "build", "--network=none", "--tag", tag, "--iidfile", str(iid), str(ctx)],
                       check=True, timeout=300)
        image = iid.read_text().strip()
        # A successful live installation is required before claiming support.
        subprocess.run(["docker", "run", "--rm", "--network=none", "--cap-add=NET_ADMIN",
                        "--entrypoint=network-policy", image, "deny-all"],
                       check=True, timeout=30, stdout=subprocess.DEVNULL)
        return tag


class GameDockerEnvironment(DockerEnvironment):
    """Selected through Harbor's native environment import_path for game jobs."""

    def __init__(self, *args, environment_dir, network_policy=None, phase_network_policies=(), **kwargs):
        self._offline = environment_dir.name == "tests"
        policies = (network_policy, *phase_network_policies)
        compose = environment_dir / "docker-compose.yaml"
        if kwargs.get("extra_docker_compose"):
            raise ValueError("game network isolation forbids extra Compose overrides")
        if self._offline:
            if any(p is None or p.network_mode != NetworkMode.NO_NETWORK for p in policies):
                raise ValueError("game verifier must be offline at startup and during grading")
            if compose.exists():
                raise ValueError("game verifier must be a single offline service")
        elif any(p is None or p.network_mode != NetworkMode.ALLOWLIST for p in policies):
            raise ValueError("game agent and setup require an allowlist")
        elif compose.exists():
            # Harbor skips services with explicit networking when adding its proxy.
            services = yaml.safe_load(compose.read_text(encoding="utf-8"))["services"]
            for name, service in services.items():
                if name == "rcb_monitor" and service.get("network_mode") == "none":
                    continue
                if name not in {"main", "sim"} or "networks" in service or "network_mode" in service:
                    raise ValueError(f"unexpected game network override for {name}")
        super().__init__(*args, environment_dir=environment_dir, network_policy=network_policy,
                         phase_network_policies=phase_network_policies, **kwargs)

    def _requires_egress_control(self, **policies):
        return not self._offline and super()._requires_egress_control(**policies)

    @property
    def capabilities(self):
        caps = super().capabilities
        if self._offline and not self._is_windows_container:
            return caps.model_copy(update={"disable_internet": True})
        return caps

    @property
    def _docker_compose_paths(self):
        paths = super()._docker_compose_paths
        if self._offline:
            paths.append(COMPOSE_NO_NETWORK_PATH)
        return paths

    def _write_egress_control_services_compose_file(self):
        path = super()._write_egress_control_services_compose_file()
        if path is not None:
            # Only the proxy should be able to set packet marks for upstream traffic.
            overlay = json.loads(path.read_text())
            for service in overlay["services"].values():
                service["cap_drop"] = ["NET_RAW", "NET_ADMIN"]
            path.write_text(json.dumps(overlay))
        return path

    @classmethod
    def _egress_control_kernel_support(cls):
        return super()._egress_control_kernel_support() or bool(_loopback_sidecar())

    async def _ensure_egress_control_sidecar_image_built(self):
        if super()._egress_control_kernel_support():
            await super()._ensure_egress_control_sidecar_image_built()
        else:
            self._env_vars.egress_control_sidecar_image_name = _loopback_sidecar()
