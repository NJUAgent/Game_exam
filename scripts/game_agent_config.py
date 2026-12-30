"""Inspect local Harbor configuration before staging selected game tasks."""

import os
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from functools import cache
from io import StringIO
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harbor.models.job.config import JobConfig
    from harbor.models.trial.config import AgentConfig


def effective_agent_id(agent: "AgentConfig") -> str:
    """Reject ambiguity where Harbor would prefer a native name over import_path."""
    if agent.import_path is not None and agent.name is not None:
        from harbor.agents.installed.acp_registry import is_acp_registry_shorthand
        from harbor.models.agent.name import AgentName

        if agent.name in AgentName.values() or is_acp_registry_shorthand(agent.name):
            raise ValueError("Use either a built-in/ACP agent name or import_path, not both")
    # A custom config may give its imported class a human-readable display name.
    identity = agent.import_path if agent.import_path is not None else agent.name
    if not identity or not identity.strip():
        raise ValueError("Missing Harbor agent identity")
    return identity


@cache
def _config_command():
    # Same option schema and config builder as `harbor job init`. Never invoke
    # `harbor run` here: it would attach plugins, import agents and start a job.
    import typer
    from harbor.cli.jobs import build_job_config
    from harbor.cli.utils import SAMPLE_FLAG_CONTEXT_SETTINGS

    app = typer.Typer()
    app.command(context_settings=SAMPLE_FLAG_CONTEXT_SETTINGS)(build_job_config)
    return typer.main.get_command(app)


@contextmanager
def _preview():
    # The native builder loads .env.local and --env-file into os.environ and
    # can echo malformed config text. Keep both effects out of a CLI preview.
    before = os.environ.copy()
    try:
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            yield
    finally:
        for key in os.environ.keys() - before.keys():
            del os.environ[key]
        for key, value in before.items():
            if os.environ.get(key) != value:
                os.environ[key] = value


def _check_local_options(options):
    from game_job_guard import PLUGIN

    # Reject selectors here, before Harbor can read a second local or remote
    # source. In the game wrapper, -p and suite filters are consumed already.
    selectors = ("path", "task_ref", "task_git_url", "task_git_commit_id", "repo",
                 "registry_url", "registry_path", "dataset_name_version", "n_tasks")
    if (any(options[k] is not None for k in selectors)
            or options["dataset_task_names"] or options["dataset_exclude_task_names"]
            or options["diff_sources"]):
        raise ValueError("Game Exam selection cannot be combined with additional Harbor task sources")
    if options["launch"] or options["server"] is not None:
        raise ValueError("Staged Game Exam tasks require local Harbor execution")
    if PLUGIN in (options["job_plugin"] or ()):
        raise ValueError("Game Exam attaches its job guard automatically")


@contextmanager
def local_config(args, *, check_sources=False):
    from harbor.cli.config_sources import is_http_url

    command = _config_command()
    with _preview():
        try:
            parsed = command.make_context("run", args.copy())
        except (SystemExit, Exception):
            raise ValueError("Invalid Harbor options for Game Exam") from None
        with parsed:
            options = parsed.params
            if options["official_config"] or options["add_leaderboard"] or any(
                is_http_url(path) for path in (options["config_path"] or ())
            ):
                raise ValueError("Game Exam selection requires a local Harbor config")
            if check_sources:
                _check_local_options(options)
            try:
                config = command.invoke(parsed)
            except (SystemExit, Exception):
                raise ValueError("Cannot resolve local Harbor config. Check the profile and run options.") from None
            yield config


def validate_game_sources(args: list[str], *, restricted_launch=False) -> "JobConfig | None":
    """Validate the operator's layers, returning their native config for preview."""
    if not args:
        return None
    with local_config(args, check_sources=True) as config:
        # tasks=[] actively clears the wrapper's first config.
        if "tasks" in config.model_fields_set or config.datasets or config.source_jobs:
            raise ValueError("Game Exam profiles cannot set tasks, add datasets or derive from source_jobs")
        for agent in config.agents:
            effective_agent_id(agent)
        if restricted_launch:
            # Use Harbor's --env-file scope before _preview restores the host.
            from game_network import validate_run
            validate_run(config, resolve_connections=True)
        return config


def resolve_agent_id(args: list[str]) -> str | None:
    """Resolve local Harbor options once per selection, never once per task."""
    if not any(a.startswith(("-a", "-c")) or a.partition("=")[0] in {
        "--agent", "--agent-import-path", "--config", "--official-config",
    } for a in args):
        return None

    with local_config(args) as config:
        return agent_identity(config)


def agent_identity(config: "JobConfig | None") -> str:
    """Return the effective identity after Harbor has merged profiles and flags."""
    if config is None:
        from harbor.models.trial.config import AgentConfig
        return AgentConfig().name
    identities = {effective_agent_id(agent) for agent in config.agents}
    if len(identities) != 1:
        raise ValueError("Instruction selection requires one Harbor agent identity")
    return identities.pop()
