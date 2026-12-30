"""Host contract for explicit, simulator-sealed controller submissions."""

JOB_PLUGIN = "program_clock:ProgramClock"


def validate_instance(value, schema):
    # The standalone bundle contains config_schema but no host-side scripts.
    from config_schema import validate_instance as validate

    return validate(value)


def cutoff_note(bench, name, mode):
    return (
        "Reading, editing, validation and practice share this wall-clock budget. "
        "Check status()['remaining_s'] and allow time for submit() to finish. "
        "The last accepted submission is sealed when the session ends. "
        "Official matches run separately."
    )


def describe_interface(instance, mode):
    from game_exams import instance_interface

    return dict(
        instance_interface(instance, mode),
        protocol=instance["program_protocol"],
        action_method="submit",
        action_mode="javascript-controller",
        timing="practice-then-evaluate",
        decision_ticks=instance["decision_ticks"],
        match_ticks=instance["match_ticks"],
    )


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    import game_network
    from benchmark_tools.collection import validate_sim_hook
    from game_registry import ROOT
    # Keep the collection hook in GameRecords' per-benchmark import fingerprint.
    from program_clock import MONITOR_ARTIFACT

    task, config, instance = exam
    meta = config["metadata"]
    if (exam.mode != "standard" or meta["protocol"] != schema.PROGRAM
            or config["agent"]["timeout_sec"] != instance["development_s"]
            or exam.agent_instructions != {"by_type": {"coding": "instruction.md"}}
            or meta.get("instruction_selection", {}).get("agent_type", "") not in ("", "coding")):
        raise ValueError("RTS Arena requires the frozen coding task and development clock")
    if (any(config["agent"].get(k) != v for k, v in game_network.policy(task).items())
            or config["environment"].get("network_mode") != "no-network"):
        raise ValueError("expected isolated RTS Arena services")
    hooks = config["verifier"]["collect"]
    if [h["service"] for h in hooks] != ["rcb_monitor", "main", "sim"]:
        raise ValueError("invalid RTS collection order")
    validate_sim_hook(task, hooks[-1], record="entry.json")
    if config["artifacts"] != [
        MONITOR_ARTIFACT,
        {"source": "/data/entry.json", "service": "sim"},
        {"source": "/data/practice.jsonl", "service": "sim"},
        "/app/output/",
    ]:
        raise ValueError("missing or unexpected RTS artifacts")
    for name, expected in schema.bindings(schema_file.parent, ROOT).items():
        copied, errors = files_image.copied_from(task / name, index=images)
        if errors or copied != expected:
            raise ValueError(f"{task.name}: unexpected RTS files in {name}: {errors}")
    return task / "environment/sim/instance.json"
