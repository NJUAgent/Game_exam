"""Small Docker compatibility layer for Game Exam's sealed Harbor tasks."""

import asyncio
import tempfile
from pathlib import Path

from harbor.environments.tar_transfer import extract_dir
from harbor.utils.path_safety import copy_tree_no_follow
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.task.config import NetworkMode

from game_network import check_agent_hosts, phase_records


SEALED_DIRS = ("/logs/artifacts", "/app/output/")


class GameDockerEnvironment(DockerEnvironment):
    def __init__(self, *args, mounts=None, auto_mounts=None, **kwargs):
        # RCB identifies main by /logs/agent on its first sighting of the
        # container. Harbor's ensure_dirs runs later, after Compose is up.
        # Give that directory a trial-local Docker volume at creation time.
        # No host binding, no change to verifier mounts or log collection.
        agent_logs = "/logs/agent"
        agent_env = any(m["target"] == agent_logs for m in auto_mounts or ())
        if (agent_env
                and not any(m["target"] == agent_logs for m in mounts or ())
                and not getattr(getattr(self, "options", None), "auto_mounting", False)
                and not kwargs.get("auto_mounting")):
            mounts = [*(mounts or []), {"type": "volume", "target": agent_logs}]
        super().__init__(*args, mounts=mounts, auto_mounts=auto_mounts, **kwargs)
        # GameRecords supports one phase per environment and a separate verifier.
        self._game_role = "agent" if agent_env else "verifier"
        phases = kwargs.get("phase_network_policies") or ()
        self._game_phase = phases[0] if len(phases) == 1 else None

    def validate_network_policy_support(self, network_policy=None):
        super().validate_network_policy_support(network_policy)
        policy = network_policy or self.network_policy
        # Harbor may augment a restricted phase with inferred model endpoints
        # after the job plugin has checked the explicit host list.
        if policy.network_mode == NetworkMode.ALLOWLIST:
            check_agent_hosts([h for h in policy.allowed_hosts if h != "sim"])

    def _record_phase(self):
        sink = phase_records.get()
        if sink is None or self.network_policy != self._game_phase:
            return
        job, records = sink
        trial = self.trial_paths.trial_dir
        if trial.parent.resolve() == job:
            records.setdefault(trial.name, {})[self._game_role] = self.network_policy.model_dump(
                mode="json", include={"network_mode", "allowed_hosts"}
            )

    async def set_network_policy(self, network_policy):
        # Harbor validates and applies its resolved policy before updating this property.
        await super().set_network_policy(network_policy)
        self._record_phase()

    async def start(self, force_build: bool):
        await super().start(force_build=force_build)
        self._record_phase()  # No switch occurs when setup already uses the execution policy.
        if not (self.environment_dir / "rcb_monitor/limits.json").is_file():
            return
        # Very short oracle runs can otherwise seal before the first sample.
        # Wait during setup, never sleep inside a game or extend its deadline.
        result = await self.exec(
            """for i in {1..150}; do
                if grep -Eq '"own":[[:space:]]*[{]' /run/rcb-limits/usage.json 2>/dev/null; then
                    exit 0
                fi
                sleep 0.1
            done
            exit 1""", timeout_sec=20,
        )
        if result.return_code:
            raise RuntimeError("Resource monitor did not publish a main-container measurement")

    async def service_is_dir(self, path, *, service=None, user=None):
        # The collector deliberately stops main before extraction. An exec
        # probe can no longer tell these two fixed directories from files.
        # Use Harbor's filtered directory transfer, including its link checks.
        if self.is_main_service(service) and path in SEALED_DIRS:
            return True
        return await super().service_is_dir(path, service=service, user=user)

    async def service_download_dir(self, source_dir, target_dir, *, service=None):
        if not self.is_main_service(service) or source_dir not in SEALED_DIRS:
            return await super().service_download_dir(source_dir, target_dir, service=service)
        # Docker's normal "dir/." follows a substituted root symlink. Ask for
        # "dir" itself instead, preserving the root's type in the tar stream.
        container = await self._platform._resolve_service_container("main")
        source = source_dir.rstrip("/")
        with tempfile.TemporaryFile() as archive:
            proc = await asyncio.create_subprocess_exec(
                *self._engine_cmd("cp", f"{container}:{source}", "-"),
                stdout=archive, stderr=asyncio.subprocess.PIPE,
            )
            try:
                _, stderr = await proc.communicate()
            except asyncio.CancelledError:
                if proc.returncode is None:
                    proc.kill()
                await proc.wait()
                raise
            if proc.returncode:
                raise RuntimeError(f"Cannot collect {source}: {stderr.decode(errors='replace')}")
            archive.seek(0)
            await asyncio.to_thread(_extract_sealed, archive, Path(source).name, Path(target_dir))


def _extract_sealed(archive, name, target):
    """Validate the root before exposing anything to the verifier."""
    with tempfile.TemporaryDirectory(prefix="game-sealed-") as tmp:
        root = Path(tmp)
        refused = extract_dir(archive, root)
        source = root / name
        if (refused or list(root.iterdir()) != [source] or not source.is_dir()
                or source.is_symlink() or any(p.is_symlink() for p in source.rglob("*"))):
            raise ValueError(f"Invalid sealed directory: {name}")
        copy_tree_no_follow(source, target)
