"""Optional host-side deployment helpers for Python controllers using Harbor credentials."""
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import tempfile

from harbor.agents.agent_auth_resolution import ModelConnectionSpec, require_model_api_key
from harbor.agents.installed.base import (
    AgentAuthenticationError, ApiInternalServerError, ApiRateLimitError,
    ErrorPattern, NetworkConnectionError, UnknownApiError,
)
from harbor.models.model_api_format import ModelApiFormat
from harbor.models.trial.config import AgentConfig

from agents.common.model import provider
from game_exams import load_exam
from game_instructions import DEFAULT, agent_instruction_record

MODEL_CONNECTION = ModelConnectionSpec(
    supported_api_formats=[ModelApiFormat.OPENAI_CHAT_COMPLETIONS],
    default_api_format_by_provider={"default": ModelApiFormat.OPENAI_CHAT_COMPLETIONS},
    # Expose the provider endpoint to Harbor's network planner. The controller
    # still uses its fixed official URL and receives only the validated key.
    inject_default_base_url=True,
    base_url_destination_names={"default": None},
    api_key_destination_names={"deepseek": "DEEPSEEK_API_KEY", "openai": "OPENAI_API_KEY"},
)
ERROR_PATTERNS = [
    ErrorPattern(r"model error: .* HTTP 40[13]", AgentAuthenticationError),
    ErrorPattern(r"model error: .* HTTP 429", ApiRateLimitError),
    ErrorPattern(r"model error: .* HTTP 5\d\d", ApiInternalServerError),
    ErrorPattern(r"model error: .* (connection failed|request timed out)", NetworkConnectionError),
    ErrorPattern(r"model error: .*", UnknownApiError),
    ErrorPattern(r"controller error: .*", NetworkConnectionError),
]


def check_credentials(connection, agent_name):
    require_model_api_key(connection, agent_name=agent_name)
    # A Chat Completions transport override can otherwise select another
    # provider's credential when the expected variable is absent.
    host, expected = provider(f"{connection.provider}/{connection.model_id}")
    if connection.api_key_source_name != expected or connection.api_key_destination_name != expected:
        raise AgentAuthenticationError(f"{agent_name} requires {expected} for {host}")
    url = connection.inference_base_url or connection.user_supplied_base_url
    if url and url.rstrip("/") not in {f"https://{host}", f"https://{host}/v1"}:
        raise ValueError(f"{agent_name} only supports the official endpoint for {host}")


def copy_controller(directory: Path, runner: Path, extra: dict[str, Path]) -> str:
    """Copy only explicitly listed controller files. Return a stable content digest."""
    root = Path(__file__).resolve().parents[1]
    files = {"gen.py": runner, "agents/__init__.py": root / "__init__.py", **extra}
    for name in ("__init__", "model"):
        files[f"agents/common/{name}.py"] = root / "common" / f"{name}.py"
    digest = hashlib.sha256()
    for name, source in sorted(files.items()):
        dest = directory / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        digest.update(name.encode() + b"\0" + hashlib.sha256(dest.read_bytes()).digest())
    return digest.hexdigest()


async def upload_controller(agent, environment, options, bundle):
    """Enforce the same Exam binding on plain Harbor jobs without a job plugin."""
    exam = load_exam(environment.environment_dir.parent)
    identity = f"{type(agent).__module__}:{type(agent).__name__}"
    config = AgentConfig(import_path=identity, kwargs=options)
    record = agent_instruction_record(exam.path, exam.config, config)
    if record["source"] == DEFAULT:
        raise ValueError("A dedicated instruction is required")
    provider(agent.model_name)
    with tempfile.TemporaryDirectory() as tmp:
        digest = bundle(Path(tmp), exam.benchmark)
        await environment.upload_dir(Path(tmp), "/app/output")
    from game_instructions import simulator_view
    source = exam.instance["observation_profile"]
    if record.get("agent_type") in ("direct_llm", "direct_vlm"):
        profile = simulator_view(exam.benchmark, record)
        if profile:
            agent.source_profile = source
            return profile, digest
    return source, digest


async def run_controller(agent, environment, instruction, filename, **options):
    """Use Harbor's resolved credential only for the controller process."""
    connection = agent.model_connection
    agent.check_model_credentials(connection)
    cfg = dict(instruction=instruction, model_name=agent.model_name, profile=agent.profile,
               controller_sha256=agent.controller_sha256, timeout=agent.options.request_timeout_sec,
               max_tokens=agent.options.max_tokens, **options)
    if getattr(agent, "source_profile", None):
        cfg["source_profile"] = agent.source_profile
    remote = f"/tmp/{filename}"
    await agent._upload_config_text(environment, content=json.dumps(cfg), remote_path=remote, filename=filename)
    cmd = "python3 -B /app/output/gen.py " + shlex.join([remote, str(agent.environment_logs_dir)])
    await agent.exec_as_agent(environment, command=cmd, env={connection.api_key_destination_name: connection.api_key})
