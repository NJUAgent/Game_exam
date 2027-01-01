"""Run Harbor's native Codex once in each private kitchen workspace."""
import asyncio
import os
from pathlib import Path
from shlex import quote

from harbor.agents.installed.codex import Codex
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.agent.context import AgentContext


def role_instruction(instruction):
    """Substitute the two players' actual limits for the coordinator budget."""
    heading, resources, tail = instruction.partition("## Resources\n")
    _, limit, timing = tail.partition("\n## Time limit\n")
    if not resources or not limit:
        raise ValueError("Missing kitchen resource or time section")
    role = ("Each role has its own container with **1 CPU**, **1 GiB of memory** and "
            "**128 processes and threads**. No GPU is available. The shared clock and your limits "
            "appear in `/run/rcb-limits/usage.json`. This file does not measure live usage.\n")
    return heading + resources + role + limit + timing


class RoleEnvironment:
    # Uploads already belong to the role user, so Codex can skip its root chown.
    default_user = None

    def __init__(self, environment, service, extra_env):
        self.environment = environment
        self.service = service
        self.extra_env = extra_env

    async def exec(self, command, cwd=None, env=None, timeout_sec=None, user=None):
        # Harbor uses sh for sidecars, while its native Codex commands require Bash.
        return await self.environment.service_exec(
            f"python /opt/game/guard.py bash -c {quote(command)}", service=self.service, cwd=cwd or "/app",
            env={**self.extra_env, **(env or {})},
            timeout_sec=timeout_sec, user=user or "player",
        )

    async def upload_file(self, source_path, target_path):
        await self.environment._run_docker_compose_command(
            ["exec", "-T", "--user", "player", self.service,
             "sh", "-c", 'umask 077; cat > "$1"', "sh", target_path],
            stdin_data=Path(source_path).read_bytes(),
        )


async def setup_kitchen(environment):
    if not isinstance(environment, DockerEnvironment):
        raise ValueError("Collab-Overcooked needs Harbor's Linux Docker environment")
    isolation = await environment.service_exec("test ! -e /status && test ! -e /role && test ! -e /evidence",
                                               service="main")
    if isolation.return_code:
        raise ValueError("Kitchen data exposed to the coordinator")
    key = os.environ.get("COLLAB_API_KEY", "").strip()
    if not key:
        raise ValueError("Set COLLAB_API_KEY for the similarity service")
    await environment._run_docker_compose_command(
        ["exec", "-T", "--user", "65534", "similarity", "sh", "-c",
         "until test -p /dev/shm/embedding.pipe; do sleep 0.1; done; cat > /dev/shm/embedding.pipe"],
        stdin_data=key.encode(), timeout_sec=60,
    )


class PairedCodex(Codex):
    def __init__(self, logs_dir, **kwargs):
        super().__init__(logs_dir=logs_dir, **kwargs)
        self.roles = {}
        for role in ("chef", "assistant"):
            role_dir = Path(logs_dir) / role
            role_dir.mkdir(parents=True, exist_ok=True)
            self.roles[role] = Codex(logs_dir=role_dir, **kwargs)

    def version(self):
        # Harbor detects the installed CLI in the two workspaces. The coordinator
        # never installs or runs a third copy.
        roles = getattr(self, "roles", {})
        versions = {seat.version() for seat in roles.values()}
        return versions.pop() if len(roles) == 2 and len(versions) == 1 else None

    async def setup(self, environment):
        await setup_kitchen(environment)
        async with asyncio.TaskGroup() as tasks:
            for role, agent in self.roles.items():
                tasks.create_task(agent.setup(RoleEnvironment(environment, role, agent.extra_env)))
        if self.version() in (None, "", "unknown"):
            raise ValueError("Both kitchen roles must report the same installed version")

    async def run(self, instruction, environment, context):
        return await run_seats(instruction, environment, context, self.roles, RoleEnvironment)

    def populate_context_post_run(self, context):
        # The two native trajectories have already been processed in their own directories.
        return None


async def run_seats(instruction, environment, context, roles, environment_cls):
    instruction = role_instruction(instruction)
    result = await environment.service_exec("touch /status/start", service="sim")
    if result.return_code:
        raise RuntimeError("Cannot start the kitchen simulator")

    async def play(role, agent):
        scoped = environment_cls(environment, role, agent.extra_env)
        role_context = AgentContext()
        try:
            await agent.run(f"Your role is {role.title()}.\n\n{instruction}", scoped, role_context)
        finally:
            await environment.service_exec(f"touch /status/{role}-finished", service="sim")
            agent.logs_dir.mkdir(parents=True, exist_ok=True)
            try:
                await environment.service_download_dir("/logs/agent", agent.logs_dir, service=role)
                await environment.service_download_dir("/app/output", agent.logs_dir / "output", service=role)
            finally:
                await environment.stop_service(role)
        agent.populate_context_post_run(role_context)
        return role_context

    async with asyncio.TaskGroup() as tasks:
        runs = [tasks.create_task(play(role, agent)) for role, agent in roles.items()]
    seats = {role: run.result().metadata for role, run in zip(roles, runs)}
    if any("direct" in (value or {}) for value in seats.values()):
        context.metadata = {"seats": seats, "trajectory_complete": all(
            (value or {}).get("trajectory_complete") is True for value in seats.values())}
    for name in ("n_input_tokens", "n_output_tokens", "n_cache_tokens", "cost_usd"):
        values = [getattr(run.result(), name) for run in runs]
        if all(value is not None for value in values):
            setattr(context, name, sum(values))
    result = await environment.service_exec(
        "while [ ! -s /status/state ]; do sleep 0.2; done; test \"$(cat /status/state)\" = complete",
        service="sim", timeout_sec=30,
    )
    if result.return_code:
        raise RuntimeError("The kitchen simulator did not complete")
