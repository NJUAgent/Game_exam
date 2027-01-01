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

    if len(config.agents) != 1 or effective_agent_id(config.agents[0]) not in {
        "collab_codex:PairedCodex", "collab_direct:PairedDirect"
    }:
        raise ValueError("Use run_pair.py for this two-seat task")
    agent = config.agents[0]
    if len(agent.extra_allowed_hosts or []) != 1:
        raise ValueError("The kitchen needs a single approved inference endpoint")
    if effective_agent_id(agent) == "collab_direct:PairedDirect":
        from agents.common.model import provider
        if agent.kwargs.get("input_mode") != "text" or agent.extra_allowed_hosts != [provider(agent.model_name)[0]]:
            raise ValueError("Expected the official endpoint for the paired text model")
        return
    # Only the CLI probe needs the native tool name. Leave the real job and lock intact.
    native = agent.model_copy(update={"name": "codex", "import_path": None})
    check_tools(config.model_copy(update={"agents": [native]}), {images["chef"], images["assistant"]})


def report_verdict(final, metrics, rewards):
    """Match live delivery to independently graded timing and plan completion."""
    live = final["metrics"]
    if set(live) != {"delivered", "kitchen_steps", "oven_plate_steps"}:
        return False
    if (live["delivered"] != int(final["success"]) or final["success"] != final["terminated"]
            or live["kitchen_steps"] != final["steps"] or final["success"] != (final["return"] > 0)):
        return False
    from game_schemas import load_schema
    schema = load_schema("collab_overcooked")
    deadline = schema.deadline(final["env_id"])
    in_time = int(bool(live["delivered"]) and final["steps"] <= deadline)
    pc = rewards["PC"]
    if (not 0 <= pc <= 1 or rewards["delivered"] != live["delivered"]
            or rewards["SR"] != in_time or rewards["on_time"] != in_time
            or rewards["late"] != live["delivered"] - in_time
            or rewards["success"] != in_time or rewards["exam_score"] != 70 * in_time + 30 * pc):
        return False
    keys = ("SR", "PC", "native_PC", "IC", "RC", "delivered", "on_time", "late",
            "oven_corrections", "exam_score", "native_exam_score", "success",
            "result_valid", "steps", "native_episode_completed", "control_cutoff", "control_timed_out")
    return metrics["native_metrics"] == {**live, **{k: rewards[k] for k in keys}}
