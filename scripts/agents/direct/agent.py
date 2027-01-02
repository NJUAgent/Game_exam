"""Native Harbor installed agent for single-action text and vision decisions."""
from pathlib import Path
from typing import Literal

from pydantic import Field
from harbor.agents.capabilities import AgentCapabilities
from harbor.agents.installed.base import BaseInstalledAgent, with_prompt_template
from harbor.agents.options import InstalledAgentOptions

from agents.common import installed

VERSION = "1.1.0"


class DirectOptions(InstalledAgentOptions):
    input_mode: Literal["text", "image"]
    max_tokens: int = Field(default=16, ge=1, le=4096)
    request_timeout_sec: float = Field(default=30, gt=0, le=120)
    version: Literal[VERSION] | None = None


def bundle(directory: Path, benchmark: str, mode: str) -> str:
    """Stage the complete, reviewable controller, with no host paths or secrets."""
    from game_registry import get_benchmark_dir
    files = {}
    player = get_benchmark_dir(benchmark) / "direct_player.py"
    if player.is_file() and not player.is_symlink():
        if benchmark == "factorio":
            if mode != "text":
                raise ValueError("FLE requires text decisions")
            # This interface accepts multiline REPL submissions and cached receipts.
            return installed.copy_controller(directory, player, {})
        files["game_player.py"] = player
        return installed.copy_controller(directory, Path(__file__).with_name("gameplay.py"), files)
    if mode == "text":
        # Only take a public view from the registered benchmark, never the submitted task.
        source = get_benchmark_dir(benchmark) / "observation.py"
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"{benchmark}: no text observation formatter")
        files["benchmark_observation.py"] = source
    return installed.copy_controller(directory, Path(__file__).with_name("runner.py"), files)


class DirectModelAgent(BaseInstalledAgent):
    options_model = DirectOptions
    capabilities = AgentCapabilities(atif=True, base_url=True)
    MODEL_CONNECTION = installed.MODEL_CONNECTION
    ERROR_PATTERNS = installed.ERROR_PATTERNS

    @staticmethod
    def name():
        return "direct-model"

    @classmethod
    def check_model_credentials(cls, connection, **kwargs):
        installed.check_credentials(connection, cls.name())

    async def install(self, environment):
        # The task already includes Python and GameClient. No dependency downloads.
        await self.exec_as_agent(environment, "test -r /app/game_client.py && command -v python3")

    async def configure(self, environment):
        mode = self.options.input_mode
        self.profile, self.controller_sha256 = await installed.upload_controller(
            self, environment, {"input_mode": mode}, lambda path, benchmark: bundle(path, benchmark, mode)
        )

    def version(self):
        return VERSION

    @with_prompt_template
    async def run(self, instruction, environment, context):
        await installed.run_controller(self, environment, instruction, "direct.json", input_mode=self.options.input_mode)

    def populate_context_post_run(self, context):
        from agents.direct.trajectory import populate
        populate(self.logs_dir, context, self.version())
