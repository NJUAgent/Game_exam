"""Two independent direct controllers using the kitchen's isolated role sockets."""
import asyncio
from copy import copy
from pathlib import Path, PurePosixPath
from shlex import quote

from agents.direct.agent import DirectModelAgent
from collab_codex import RoleEnvironment, run_seats, setup_kitchen


class DirectSeat(RoleEnvironment):
    def __init__(self, environment, service, extra_env):
        super().__init__(environment, service, {"PYTHONPATH": "/opt/game"})

    @property
    def environment_dir(self):
        return self.environment.environment_dir

    async def upload_dir(self, source, target):
        # The common installer supplies a fresh directory of explicitly bundled files.
        root = Path(source)
        for file in sorted(root.rglob("*")):
            dest = str(PurePosixPath(target, *file.relative_to(root).parts))
            if file.is_dir():
                result = await self.exec("mkdir -p " + quote(dest))
                if result.return_code:
                    raise RuntimeError("Cannot create seat controller directory")
            else:
                await self.upload_file(file, dest)


class PairedDirect(DirectModelAgent):
    async def setup(self, environment):
        if self.options.input_mode != "text":
            raise ValueError("This kitchen requires two text players")
        await setup_kitchen(environment)
        self.roles = {}
        async with asyncio.TaskGroup() as tasks:
            for role in ("chef", "assistant"):
                agent = copy(self)
                agent.logs_dir = Path(self.logs_dir) / role
                agent.logs_dir.mkdir(parents=True, exist_ok=True)
                agent.seat = role
                self.roles[role] = agent
                tasks.create_task(agent.configure(DirectSeat(environment, role, agent.extra_env)))

    async def run(self, instruction, environment, context):
        if hasattr(self, "seat"):
            return await super().run(instruction, environment, context)
        return await run_seats(instruction, environment, context, self.roles, DirectSeat)

    def populate_context_post_run(self, context):
        if hasattr(self, "seat"):
            super().populate_context_post_run(context)
