"""Small Docker compatibility layer for Game Exam's sealed Harbor tasks."""

import asyncio
import json
import tempfile
from pathlib import Path

from harbor.environments.tar_transfer import extract_dir
from harbor.utils.path_safety import copy_tree_no_follow
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.task.config import NetworkMode

from game_network import PRIVATE, check_agent_hosts, phase_records
from game_offline import SIDECAR, audit, prepared, validate_rendered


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
        # Harbor passes no execution phase for --install-only. Never grant a
        # game or model route just to check an installed tool.
        if agent_env and not phases and self.network_policy.network_mode == NetworkMode.NO_NETWORK:
            self._game_phase = self.network_policy

        self._offline_images = None
        self._isolation = None

    def validate_network_policy_support(self, network_policy=None):
        super().validate_network_policy_support(network_policy)
        policy = network_policy or self.network_policy
        # Harbor may augment a restricted phase with inferred model endpoints
        # after the job plugin has checked the explicit host list.
        if getattr(self, "_offline_images", None) and (
                policy.network_mode == NetworkMode.PUBLIC or
                policy.network_mode == NetworkMode.ALLOWLIST and policy != self._game_phase):
            raise ValueError("restricted trial cannot widen its resolved Harbor policy")
        if policy.network_mode == NetworkMode.ALLOWLIST:
            check_agent_hosts([h for h in policy.allowed_hosts if h != "sim"])

    def _record_phase(self):
        if self._offline_images and self._isolation:
            sequence = self._isolation["policy_sequence"]
            policy = self.network_policy.model_dump(mode="json")
            if not sequence or sequence[-1] != policy:
                sequence.append(policy)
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

    async def _ensure_egress_control_sidecar_image_built(self):
        if self._offline_images:
            self._env_vars.egress_control_sidecar_image_name = self._offline_images[SIDECAR]
        else:
            await super()._ensure_egress_control_sidecar_image_built()

    def _write_egress_control_services_compose_file(self):
        # Extend Harbor's own last overlay. Never attach main directly to a bridge.
        path = super()._write_egress_control_services_compose_file()
        if not self._offline_images:
            return path
        if not path or self._egress_controlled_service_names() != ["main"]:
            raise ValueError("expected only main to share Harbor's egress namespace")
        data = json.loads(path.read_text())
        services = data["services"]
        for name, image in self._offline_images.items():
            services.setdefault(name, {}).update(image=image, pull_policy="never")
        data["networks"] = {"default": PRIVATE}
        sidecar = services[SIDECAR]
        sidecar["networks"] = ["default"]
        if self._model_route:
            data["networks"]["model"] = {}
            sidecar["networks"].append("model")
        path.write_text(json.dumps(data))
        return path

    async def _run_docker_compose_command(self, command, *args, **kwargs):
        if getattr(self, "_offline_images", None):
            if command[0] in ("build", "pull"):
                raise RuntimeError("images must be prepared before evaluation")
            if command[0] == "up":
                merged = await super()._run_docker_compose_command(["config", "--format", "json"])
                # Harbor merges stderr into stdout. Ignore warning lines before the JSON.
                data = merged.stdout or ""
                validate_rendered(json.loads(data[data.index("{"):]), self._offline_images, self._model_route)
                command = [*command, "--pull", "never", "--no-build"]
        return await super()._run_docker_compose_command(command, *args, **kwargs)

    async def start(self, force_build: bool):
        images = prepared.get()
        if images is not None or self.network_policy.network_mode == NetworkMode.NO_NETWORK:
            if (not images or not self._enable_egress_control or self.ssh_enabled
                    or self.extra_docker_compose_paths or self.network_policy.network_mode != NetworkMode.NO_NETWORK
                    or not self._game_phase or self._game_phase.network_mode == NetworkMode.PUBLIC
                    or self._game_role == "verifier" and self._game_phase.network_mode != NetworkMode.NO_NETWORK):
                raise ValueError("restricted game requires offline setup and the game_network:AgentNetwork plugin")
            self._offline_images = images[self.environment_dir.resolve()]
            self.validate_network_policy_support(self._game_phase)
            self._model_route = bool(set(self._game_phase.allowed_hosts) - {"sim"})
            image = self._offline_images["main"]
            # Supply the native prebuilt path on a private config copy, preserving the task and lock.
            self.task_env_config = self.task_env_config.model_copy(update={"docker_image": image})
            self._env_vars.prebuilt_image_name = image
            force_build = False
        await super().start(force_build=force_build)
        if self._offline_images:
            evidence = await asyncio.to_thread(audit, self.session_id.lower(), self._offline_images, self._model_route)
            self._isolation = evidence
            evidence["policy_sequence"] = []
            sink = phase_records.get()
            if sink and self.trial_paths.trial_dir.parent.resolve() == sink[0]:
                trial = sink[1].setdefault(self.trial_paths.trial_dir.name, {})
                trial.setdefault("isolation", {})[self._game_role] = evidence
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

    async def service_exec(self, command, *, service=None, **kwargs):
        # Harbor switches back to deny-all before collect. Do not reopen the
        # agent network or share agent-writable volumes with a trusted service.
        if (service == "sim" and command.startswith("kill -USR1 $(cat /data/server.pid);")
                and (self.environment_dir / "sim" / "controller-submission").is_file()):
            if not getattr(self, "_controller_stopped", False):
                raise RuntimeError("Controller collection requires a successful main stop")
            self._controller_stopped = False
            await self._deliver_controller()
        result = await super().service_exec(command, service=service, **kwargs)
        if service == "main" and command == "kill -9 -1 2>/dev/null; exit 0":
            self._controller_stopped = result.return_code == 0
        return result

    async def _deliver_controller(self):
        """Deliver a single regular file, never a caller-supplied path or command."""
        with tempfile.TemporaryDirectory(prefix="game-controller-") as tmp:
            root = Path(tmp) / "output"
            await self.service_download_dir("/app/output/", root, service="main")
            file = root / "solution.py"
            if not file.is_file() or file.is_symlink():
                return  # The simulator scores a missing file as a missing answer.
            await self._run_docker_compose_command(
                ["cp", str(file), "sim:/incoming/solution.py"], check=True, timeout_sec=60
            )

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
