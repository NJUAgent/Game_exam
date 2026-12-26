"""Install official DSH for Harbor's native ACP agent; no model or game loop here."""

import copy
import json

from pydantic import Field
from harbor.agents.installed.acp import AcpAgent, AcpOptions
from harbor.agents.installed.node_install import nvm_node_install_snippet


DEFAULT_MAX_OUTPUT_TOKENS = 40_000


# A native Cordis patch: retain DSH's coding tools and prompt, with no external
# search/delegation or interactive account store in a disposable evaluation.
GAME_PATCH = [
    {"id": "llm-deepseek", "config": {
        "apiKeyEnv": "DEEPSEEK_API_KEY", "maxTokens": DEFAULT_MAX_OUTPUT_TOKENS,
        "retryPolicy": {"mode": "normal", "maxRetries": 0},
    }},
    *({"id": name, "disabled": True} for name in (
        "credentials", "authorization", "deepseek-account",
        "tool-web", "tool-subagent", "tool-subagent-fork",
        "tool-subagent-control",
    )),
]


class DeepSeekHarnessOptions(AcpOptions):
    max_output_tokens: int = Field(
        default=DEFAULT_MAX_OUTPUT_TOKENS, strict=True, ge=1, le=65536
    )


class DeepSeekHarness(AcpAgent):
    """Harbor 0.31.0 installs Node 22; DSH requires Node >= 24.9.

    Keep ACP launch, model selection, permissions, cancellation and trajectories
    inherited. Prepare npm dependencies during setup, before agent.run().
    Task-side resource monitoring can already be counting this setup time.
    """

    options_model = DeepSeekHarnessOptions

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_output_tokens = self.options.max_output_tokens

    def game_patch(self):
        patch = copy.deepcopy(GAME_PATCH)
        patch[0]["config"]["maxTokens"] = self.max_output_tokens
        return patch

    def _build_dependencies_command(self, kind) -> str:
        # Harbor 0.31.0 uses legacy SDK helpers removed in ACP SDK 1.0.
        return super()._build_dependencies_command(kind) + (
            f"\n{self._UV_INSTALL_DIR}/uv pip install"
            f" --python {self._RUNNER_VENV_PATH}/bin/python agent-client-protocol==0.12.1"
        )

    def _build_node_install_command(self) -> str:
        return (
            "set -euo pipefail; "
            + nvm_node_install_snippet(node_major="24.11.1")
            + " && npm install -g @deepseek-ai/dsh@0.2.2-rc.1"
            + " && dsh --version"
        )

    async def configure(self, environment) -> None:
        # Harbor uploads the ACP runner here, including when installation is skipped.
        await super().configure(environment)
        # Catch SDK drift before paid execution, without replacing the runner.
        await self.exec_as_agent(
            environment,
            command=f"{self._RUNNER_VENV_PATH}/bin/python {self._RUNNER_REMOTE_PATH} --help",
        )
        patch = self.logs_dir / "dsh-game.patch.json"
        patch.write_text(json.dumps(self.game_patch(), indent=2) + "\n")
        await environment.upload_file(
            source_path=patch, target_path="/installed-agent/dsh-game.patch.json"
        )


class PrebuiltDeepSeekHarness(DeepSeekHarness):
    """Read-only toolchain image; native ACP setup only verifies and uploads files.

    Deliberately fail if the image is absent/incompatible. Never fall back to a
    network installation while the task's resource monitor is counting time.
    """

    _RUNNER_VENV_PATH = "/opt/game-exam-dsh/acp"

    def _build_dependencies_command(self, kind) -> str:
        if kind != "local":
            raise ValueError("prebuilt DSH requires the generated local ACP distribution")
        return """set -eu
{
  test "$(/opt/game-exam-dsh/node/bin/node --version)" = v24.11.1 &&
  /opt/game-exam-dsh/acp/bin/python -c 'import sys; from importlib.metadata import version; from acp import text_block; assert sys.version_info[:2] == (3, 12); assert version("agent-client-protocol") == "0.12.1"' &&
  /opt/game-exam-dsh/node/bin/node -e 'if (require("/opt/game-exam-dsh/npm/node_modules/@deepseek-ai/dsh/package.json").version !== "0.2.2-rc.1") process.exit(1)'
} || { echo 'Missing or incompatible prebuilt DSH tools; run scripts/prepare_dsh_image.py before starting the job.' >&2; exit 1; }
"""
