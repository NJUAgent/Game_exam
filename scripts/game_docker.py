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
from game_opponent import MODEL, Opponent
from game_offline import SIDECAR, audit, prepared, validate_rendered


SEALED_DIRS = ("/logs/artifacts", "/app/output/")


class GameDockerEnvironment(DockerEnvironment):
    @classmethod
    def _egress_control_kernel_support(cls):
        plan = prepared.get()
        tested = getattr(plan, "checked_wsl_sidecar", None)
        if tested and plan and all(row.get(SIDECAR) == tested for row in plan.values()):
            return True
        return super()._egress_control_kernel_support()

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
                if self._opponent and not self._opponent_task:
                    self._opponent_task = asyncio.create_task(self._opponent.serve())
                    startup = asyncio.create_task(super()._run_docker_compose_command(command, *args, **kwargs))
                    try:
                        done, _ = await asyncio.wait([startup, self._opponent_task],
                                                     return_when=asyncio.FIRST_COMPLETED)
                        if self._opponent_task in done:
                            self._opponent_task.result()
                            raise RuntimeError("opponent exited during setup")
                        return startup.result()
                    finally:
                        if not startup.done():
                            startup.cancel()
                            await asyncio.gather(startup, return_exceptions=True)
        return await super()._run_docker_compose_command(command, *args, **kwargs)

    _opponent = None
    _opponent_task = None

    async def _close_opponent(self):
        if self._opponent_task:
            if getattr(self, "_isolation", None) is not None:
                self._isolation["opponent"] = {
                    "model": MODEL, "requests": self._opponent.calls,
                    "failed": self._opponent.failed,
                }
            self._opponent_task.cancel()
            await asyncio.gather(self._opponent_task, return_exceptions=True)
            await self._opponent.close()
            self._opponent_task = None

    async def stop(self, delete: bool):
        try:
            await self._close_opponent()
        finally:
            await super().stop(delete=delete)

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
        if self._offline_images and "opponent" in self._offline_images:
            if self._game_role != "agent":
                raise ValueError("opponent is forbidden during verification")
            self._opponent = Opponent(self.session_id.lower(), self._offline_images["opponent"])
        try:
            await super().start(force_build=force_build)
        except BaseException:
            await self._close_opponent()
            raise
        if self._offline_images:
            evidence = await asyncio.to_thread(audit, self.session_id.lower(), self._offline_images, self._model_route)
            if getattr(images, "checked_wsl_sidecar", None):
                evidence["egress_policy"] = "harbor-0.31.0-wsl2-loopback"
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
