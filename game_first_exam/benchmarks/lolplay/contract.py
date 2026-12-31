"""Host-side contract for externally clocked PNG and pixel input."""
EXTERNAL_REALTIME = (
    "The session budget includes setup, tools and waiting. The first observation "
    "prepares the native game. Its 600-second clock starts when setup finishes. "
    "The time_left_s field reports the remaining native time."
)
CUTOFF_NOTES = {"external_realtime": EXTERNAL_REALTIME}


def validate_instance(value, schema):
    return schema.validate(value)


def describe_interface(instance, mode):
    from game_exams import instance_interface
    if mode != "realtime":
        raise ValueError("LOLPlay requires realtime mode")
    return {**instance_interface(instance, mode), "action_method": "step"}


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools.collection import validate_sim_hook
    from game_registry import ROOT

    task, config, instance = exam
    if (exam.mode != "realtime" or config["agent"]["timeout_sec"] != 1320
            or config["metadata"]["protocol"] != schema.PROTOCOL):
        raise ValueError(f"{task.name}: invalid LOLPlay mode or budget")
    runtime = ROOT / "game_first_exam/runtime"
    bindings = {
        "environment/Dockerfile": {"/app/game_client.py": runtime / "game_client.py",
                                   "/app/external_client.py": runtime / "external/external_client.py",
                                   "/app/service_connection.py": ROOT / "shared/connection/service_connection.py"},
        "environment/sim/Dockerfile": {"/srv/external_server.py": runtime / "external/external_server.py",
                                       "/srv/instance_schema.py": schema_file,
                                       "/srv/metric_rules.py": schema_file.with_name("metric_rules.py")},
        "tests/Dockerfile": {"/tests/external_grade.py": runtime / "external/external_grade.py",
                             "/tests/instance_schema.py": schema_file,
                             "/tests/metric_rules.py": schema_file.with_name("metric_rules.py")},
    }
    for name, expected in bindings.items():
        copied, errors = files_image.copied_from(task / name, index=images)
        if errors or any(copied.get(dst) != src for dst, src in expected.items()):
            raise ValueError(f"{task.name}: invalid binding in {name}: {errors}")
    hooks = config["verifier"]["collect"]
    if [hook["service"] for hook in hooks] != ["sim", "rcb_monitor", "main"]:
        raise ValueError(f"{task.name}: invalid collection order")
    validate_sim_hook(task, hooks[0])
    return task / "environment/sim/instance.json"
