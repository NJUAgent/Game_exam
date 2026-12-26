"""Host bindings for a standard race with a sealed program and post-session execution."""

REQUIRE_DECLARED_TYPE = True


def job_plugin():
    from driftline_clock import PLUGIN

    return PLUGIN


def validate_instance(value, schema):
    # The same stdlib-only hook must import in an isolated verifier.
    from config_schema import validate_instance as validate

    return validate(value)


def cutoff_note(bench, name, mode):
    return (
        "Harbor times development, practice and uploads together. Check remaining_s in spec(). "
        "The last accepted submission is sealed at agent exit or timeout. The official run follows collection."
    )


def describe_interface(instance, mode):
    from game_exams import instance_interface

    return dict(
        instance_interface(instance, mode),
        protocol=instance["program_protocol"],
        action_method="submit",
    )


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools.collection import validate_sim_hook
    from game_registry import ROOT

    task, config, instance = exam
    if (
        exam.mode != "standard"
        or config["metadata"].get("protocol") != schema.PROGRAM
        or config["agent"]["timeout_sec"] != instance["development_s"]
        or exam.agent_instructions != {"by_type": {"coding": "instruction.md"}}
    ):
        raise ValueError(f"{task.name}: incompatible program interface or deadline")
    base = schema_file.parent
    runtime = ROOT / "game_first_exam/runtime"
    sim = {
        f"/srv/{f}": base / f
        for f in ("adapter.py", "instance_schema.py", *schema.PROGRAM_SIM_FILES)
    }
    for folder in schema.PROGRAM_SIM_DIRS:
        sim.update(
            {
                "/srv/" + p.relative_to(base).as_posix(): p
                for p in (base / folder).rglob("*")
                if p.is_file()
            }
        )
    sim.update(
        {
            "/srv/" + f: runtime / f
            for f in ("contracts.py", "config_schema.py", "reducers.py")
        }
    )
    paths = {
        "environment/Dockerfile": {
            "/app/game_client.py": base / "game_client.py",
            "/app/service_connection.py": ROOT
            / "shared/connection/service_connection.py",
        },
        "environment/sim/Dockerfile": sim,
        "tests/Dockerfile": {
            "/tests/" + f: runtime / f
            for f in ("grade.py", "reducers.py", "config_schema.py")
        },
    }
    paths["tests/Dockerfile"].update(
        {
            "/tests/" + f: base / f
            for f in ("instance_schema.py", "metric_rules.py", "progress.py")
        }
    )
    for file, expected in paths.items():
        copied, errors = files_image.copied_from(task / file, index=images)
        if errors or copied != expected:
            raise ValueError(
                f"{task.name}: invalid {file} bindings {errors} {sorted(copied.keys() ^ expected.keys())}"
            )
    hooks = config["verifier"]["collect"]
    if [h["service"] for h in hooks] != ["rcb_monitor", "main", "sim"]:
        raise ValueError(f"{task.name}: invalid collection order")
    validate_sim_hook(task, hooks[-1])
    return task / "environment/sim/instance.json"
