"""A Harbor Agent for screenshot-driven mouse and keyboard decisions."""
from pathlib import Path
from typing import Literal

from pydantic import Field
from harbor.agents.capabilities import AgentCapabilities
from harbor.agents.installed.base import BaseInstalledAgent, with_prompt_template
from harbor.agents.options import InstalledAgentOptions

from agents.common import installed

VERSION = "1.0.2"


class CUAOptions(InstalledAgentOptions):
    interface: Literal["canvas"]
    max_decisions: int = Field(default=40, ge=1, le=1000)
    max_tokens: int = Field(default=128, ge=1, le=512)
    request_timeout_sec: float = Field(default=30, gt=0, le=120)
    version: Literal[VERSION] | None = None


def bundle(directory: Path, benchmark: str) -> str:
    here = Path(__file__).parent
    return installed.copy_controller(directory, here / "runner.py", {
        "agents/cua/__init__.py": here / "__init__.py",
        "agents/cua/tools.py": here / "tools.py",
    })


class CUAAgent(BaseInstalledAgent):
    options_model = CUAOptions
    capabilities = AgentCapabilities(atif=True, base_url=True)
    MODEL_CONNECTION = installed.MODEL_CONNECTION
    ERROR_PATTERNS = installed.ERROR_PATTERNS

    @staticmethod
    def name():
        return "cua"

    @classmethod
    def check_model_credentials(cls, connection, **kwargs):
        installed.check_credentials(connection, cls.name())

    async def install(self, environment):
        await self.exec_as_agent(environment, "test -r /app/game_client.py && command -v python3")

    async def configure(self, environment):
        self.profile, self.controller_sha256 = await installed.upload_controller(
            self, environment, {"interface": self.options.interface}, bundle
        )

    def version(self):
        return VERSION

    @with_prompt_template
    async def run(self, instruction, environment, context):
        await installed.run_controller(self, environment, instruction, "cua.json",
                                       input_mode="image", max_decisions=self.options.max_decisions)

    def populate_context_post_run(self, context):
        from agents.common.trajectory import populate
        populate(self.logs_dir, context, self.version(), agent_name=self.name(), log_key="cua")
