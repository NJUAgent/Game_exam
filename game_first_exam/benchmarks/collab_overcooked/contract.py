"""Delegate to the shared client contract while retaining the actual collection policy."""

# Only these clients need the same single Harbor inference endpoint as main.
# The kitchen and the independent grader must never inherit this network.
HARBOR_ROLES = frozenset({"chef", "assistant", "similarity"})

CUTOFF_NOTES = {"collection": "The shared wall-clock budget includes both roles, planning and tool calls. The kitchen also enforces its native joint action limit. Only completed joint actions are scored at cutoff."}


def validate_instance(value, schema):
    # The standalone verifier has the runtime and the registered sibling schema.
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    from benchmark_tools.client_exam import validate_layout as validate
    return validate(exam, schema, images=images, schema_file=schema_file)


def check_clients(config, images):
    """Require the paired entry and check both player CLIs offline before setup."""
    from game_agent_config import effective_agent_id
    from game_offline import check_tools

    if len(config.agents) != 1 or effective_agent_id(config.agents[0]) != "collab_codex:PairedCodex":
        raise ValueError("Use run_pair.py for this two-seat task")
    agent = config.agents[0]
    if len(agent.extra_allowed_hosts or []) != 1:
        raise ValueError("The kitchen needs a single approved inference endpoint")
    # Only the CLI probe needs the native tool name. Leave the real job and lock intact.
    native = agent.model_copy(update={"name": "codex", "import_path": None})
    check_tools(config.model_copy(update={"agents": [native]}), {images["chef"], images["assistant"]})
