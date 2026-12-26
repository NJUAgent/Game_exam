"""Read native Harbor 0.31 records. Never instantiate the evaluated agent."""
import hashlib
from pathlib import Path

from harbor.agents.agent_auth_resolution import parse_model_name
from harbor.models.job.config import JobConfig
from harbor.models.job.lock import JobLock, TrialLock, _build_extra_instruction_locks
from harbor.models.job.result import JobResult
from harbor.models.task.task import Task
from harbor.publisher.packager import Packager
from harbor.models.trial.config import TrialConfig
from harbor.models.trial.error_policy import ERROR_POLICIES
from harbor.models.trial.result import TrialResult

from game_agent_config import effective_agent_id as agent_identity
from game_instructions import agent_instruction_record

PROVENANCE_SCHEMA = "game-provenance/1.4"


def finished_job(job, expected):
    """A final Harbor job accounts for all locked trials, including scored failures."""
    result = JobResult.model_validate_json((job / "result.json").read_bytes())
    stats = result.stats
    if (result.finished_at is None or type(expected) is not int or expected < 1
            or result.n_total_trials != expected or stats.n_completed_trials != expected
            or stats.n_running_trials or stats.n_pending_trials or stats.n_cancelled_trials or stats.n_retries):
        raise ValueError("Harbor job is unfinished or its trial counts disagree with the game selection")
    return result


def require_finished_trial(result, job_id):
    if result.finished_at is None:
        raise ValueError(f"{result.trial_name}: unfinished Harbor trial")
    if str(result.config.job_id) != job_id:
        raise ValueError(f"{result.trial_name}: trial belongs to a different Harbor job")


def network_record(plan, observed, *, inference_host=None, require_isolation=False):
    """Verify Docker grants against the native lock without loading the Agent or its credentials."""
    from harbor.models.task.config import NetworkMode, NetworkPolicy
    from harbor.trial.network_policy import add_inference_hosts, resolve_trial_network_plan
    from game_network import check_agent_hosts

    if not isinstance(observed, dict) or set(observed) - {"isolation"} != {"agent", "verifier"}:
        return None
    expected = resolve_trial_network_plan(
        Task(plan.task.path).config, plan.agent, plan.environment, plan.verifier, None,
        verifier_mode=plan.verifier.environment_mode,
    )
    agent = expected.agent_phase
    additional = []
    explicit = plan.agent.extra_allowed_hosts if agent.network_mode != NetworkMode.PUBLIC else []
    try:
        actual = NetworkPolicy.model_validate(observed["agent"])
        if agent.network_mode != NetworkMode.PUBLIC and not plan.agent.extra_allowed_hosts:
            additional = sorted(set(actual.allowed_hosts) - set(agent.allowed_hosts))
            check_agent_hosts(additional)
            agent = add_inference_hosts(agent, additional)
            if inference_host and not additional:
                return None
    except ValueError:
        return None
    if (agent.model_dump(mode="json") != observed["agent"]
            or expected.verifier_phase.model_dump(mode="json") != observed["verifier"]):
        return None
    if require_isolation or "isolation" in observed:
        from game_offline import verify_isolation
        if (expected.agent_env_baseline.network_mode != NetworkMode.NO_NETWORK
                or expected.verifier_env_baseline is None
                or expected.verifier_env_baseline.network_mode != NetworkMode.NO_NETWORK
                or not verify_isolation(plan.task.path, observed.get("isolation"), observed["agent"])):
            return None
    inferred = additional if plan.agent.model_name and additional == [inference_host] else []
    return {**observed, "explicit_model_hosts": list(explicit), "inferred_model_hosts": inferred,
            "unknown_model_hosts": [] if inferred else additional}


def _extra_bindings(locks):
    # ExtraInstructionLock equality in Harbor 0.31 compares only the digest.
    # Retain file vs inline, path and ordering, even for identical contents.
    return [(entry.path, entry.digest) for entry in locks or ()]


def _configured_extras(config):
    # Use the same file/inline hashing and ordering as Harbor's TrialLock.
    return _extra_bindings(_build_extra_instruction_locks(
        config.extra_instruction_paths, config.extra_instructions
    ))


def delivery_record(task, task_config, config):
    """Record the selected file and native Task.instruction before Agent processing."""
    agent = config.agents[0]
    record = agent_instruction_record(task, task_config, agent)
    if "source_sha256" not in record and task_config["agent"]["network_mode"] == "public":
        # For an untouched public task the input file is also its default source.
        record = dict(record, source_sha256=record["effective_sha256"],
                      default_sha256=record["effective_sha256"], exam_digest=(task / "DIGEST").read_text().strip())
    native = Task(task, extra_instruction_paths=config.extra_instruction_paths,
                  extra_instructions=config.extra_instructions)
    if native.has_steps:
        raise ValueError(f"{task.name}: game reports require a single Harbor task instruction")
    # Retain only fingerprints. Native config/lock own the original paths and text.
    extras = [
        {"kind": "file" if path is not None else "inline", "digest": digest,
         "path_sha256": hashlib.sha256(str(path).encode()).hexdigest() if path is not None else None}
        for path, digest in _configured_extras(config)
    ]
    template = None
    configured = agent.kwargs.get("prompt_template_path")
    if configured:
        path = Path(configured)
        if not path.is_file():
            raise ValueError(f"{task.name}: unavailable Agent prompt_template_path")
        template = {"path_sha256": hashlib.sha256(str(path).encode()).hexdigest(),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    return dict(record, extra_instructions=extras, agent_prompt_template=template,
                harbor_instruction_sha256=hashlib.sha256(native.instruction.encode()).hexdigest())


def validate_settings(config, planned):
    """Check the common resolved options of both JobConfig and TrialConfig."""
    for field in ("environment", "user_agent", "timeout_multiplier", "artifacts",
                  "agent_timeout_multiplier", "agent_setup_timeout_multiplier",
                  "verifier_timeout_multiplier", "environment_build_timeout_multiplier",
                  "override_error_policy", "install_only"):
        if getattr(config, field) != getattr(planned, field):
            raise ValueError(f"{planned.task.name}: {field} differs from trial lock")
    if config.verifier.model_dump() != planned.verifier.model_dump(exclude={"environment_mode"}):
        raise ValueError(f"{planned.task.name}: verifier differs from trial lock")
    if _configured_extras(config) != _extra_bindings(planned.extra_instructions):
        raise ValueError(f"{planned.task.name}: extra instructions differ from trial lock")


def read_job(job):
    """Resolve one locked local game selection without running agents or downloading tasks."""
    lock = JobLock.model_validate_json((job / "lock.json").read_text())
    config = JobConfig.model_validate_json((job / "config.json").read_text())
    if (len(config.agents) != 1 or config.n_samples != 1 or config.retry.max_retries != 0
            or config.is_regrade or config.install_only or config.verifier.disable):
        raise ValueError("game summary requires one graded attempt per task and no retries")
    if config.retry != lock.retry or config.n_concurrent_trials != lock.n_concurrent_trials:
        raise ValueError("job retry or concurrency settings differ from Harbor lock")
    if not config.datasets and (len(config.tasks) != len(lock.trials)
            or {entry.path for entry in config.tasks} != {plan.task.path for plan in lock.trials}):
        raise ValueError("planned local task set differs from job configuration")
    plans = {}
    for plan in lock.trials:
        task = plan.task
        if task.type != "local" or not task.path or task.path.name != task.name:
            raise ValueError("game summary requires retained local task copies with matching names")
        if task.name in plans:
            raise ValueError(f"multiple attempts for {task.name}")
        if plan.agent != config.agents[0]:
            raise ValueError("job lock agent differs from configuration")
        validate_settings(config, plan)
        if "sha256:" + Packager.compute_content_hash(task.path)[0] != task.digest:
            raise ValueError(f"{task.name}: task contents differ from Harbor lock")
        plans[task.name] = plan
    if not plans:
        raise ValueError("game summary requires a nonempty single-agent job")
    # Bind only finished attempts. Unfinished tasks remain in the plan.
    attempts = {}
    seen = set()
    for result in job.glob("*/result.json"):
        actual = TrialLock.model_validate_json((result.parent / "lock.json").read_text())
        task = actual.task
        if task.name not in plans or task.digest != plans[task.name].task.digest:
            raise ValueError("trial task differs from Harbor job lock")
        if task.name in seen:
            raise ValueError(f"multiple attempts for {task.name}")
        seen.add(task.name)
        attempts[result.parent.name] = plans[task.name]
    return config, lock, attempts


def validate_binding(path, result, planned):
    """Harbor compares TaskLocks by digest. Also bind the local task and result names."""
    actual = TrialLock.model_validate_json((path.parent / "lock.json").read_text())
    task = planned.task
    if actual.task.name != task.name or actual.task.digest != task.digest:
        raise ValueError("trial task differs from Harbor job lock")
    if (actual != planned or actual.task.path != task.path or actual.task.source != task.source
            or _extra_bindings(actual.extra_instructions) != _extra_bindings(planned.extra_instructions)):
        raise ValueError(f"{task.name}: trial lock differs from job lock")
    cfg = result.config
    if (result.trial_name != path.parent.name or cfg.trial_name != result.trial_name
            or result.task_name.rsplit("/", 1)[-1] != task.name or cfg.task.path != task.path
            or getattr(result.task_id, "path", None) != task.path):
        raise ValueError(f"{task.name}: result does not belong to this trial")
    saved = TrialConfig.model_validate_json((path.parent / "config.json").read_text())
    if cfg != saved or cfg.trial_name != saved.trial_name or cfg.job_id != saved.job_id:
        raise ValueError(f"{task.name}: result differs from trial config")
    validate_settings(cfg, planned)
    if cfg.agent != planned.agent:
        raise ValueError(f"{task.name}: agent differs from trial lock")
    if (planned.verifier.environment_mode != "separate" or planned.verifier.disable
            or (result.verifier_result and result.verifier_environment_mode != "separate")):
        raise ValueError(f"{task.name}: separate verifier required")
    agent, info = planned.agent, result.agent_info
    # A custom class' public name may legitimately differ from its import path.
    identity = agent_identity(agent)
    if not agent.import_path and ":" not in identity and identity != info.name:
        raise ValueError(f"{task.name}: agent identity differs from trial lock")
    version = agent.kwargs.get("version")
    if (version and version != "latest" and info.version and info.version != "unknown"
            and str(version).removeprefix("v") != info.version.removeprefix("v")):
        raise ValueError(f"{task.name}: agent version differs from trial lock")
    if agent.model_name and info.model_info:
        provider, model = parse_model_name(agent.model_name, skip_model_parsing=agent.skip_model_parsing)
        if (info.model_info.name not in {model, agent.model_name}
                or (provider and not agent.skip_model_parsing and info.model_info.provider != provider)):
            raise ValueError(f"{task.name}: model identity differs from trial lock")


def reward_issue(result, recorded):
    """Honor Harbor's effective policy, including step exceptions, before reading success."""
    if recorded is not result.reward_valid:
        return "evidence", "Missing or inconsistent Harbor reward_valid"
    for error in result.recorded_exceptions():
        name = error.exception_type
        if error.policy_override != result.config.override_error_policy.get(name):
            return "evidence", "Harbor exception policy differs from trial config"
        # Harbor defaults unknown exceptions to a usable reward. Game reports
        # require an explicit decision before promoting a new failure type.
        if name not in ERROR_POLICIES and (
            error.policy_override is None or error.policy_override.has_valid_reward is None
        ):
            return "evidence", f"Unclassified Harbor exception: {name}"
    if not result.reward_valid:
        return "infrastructure", "Harbor did not accept the verifier reward"
    return None


def read_result(path, raw, planned=None):
    result = TrialResult.model_validate(raw)
    if planned is not None:
        validate_binding(path, result, planned)
    return result, reward_issue(result, raw.get("reward_valid"))
