"""Host contract for editable practice followed by blind controller evaluation."""


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from game_exams import instance_interface
    # JSON is the adapter transport. The controller returns a state vector.
    return dict(instance_interface(instance, mode), protocol=instance["program_protocol"],
                action_mode="state", action_method="compute_control")


def cutoff_note(bench, name, mode):
    from benchmark_tools.collected_files import cutoff_note as submission_note
    return submission_note(bench, name, mode)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    import game_network
    from benchmark_tools.collection import validate_sim_hook
    from game_registry import ROOT

    task, config, instance = exam
    metadata = config["metadata"]
    if (exam.mode != "standard" or metadata.get("protocol") != schema.PROGRAM
            or config["agent"]["timeout_sec"] != instance["development_s"]
            or metadata.get("agent_instructions") != {"by_type": {"coding": "instruction.md"}}
            or config["verifier"]["env"].get("LSY_PANEL_KEY") != "${LSY_PANEL_KEY}"):
        raise ValueError(f"{task.name}: incompatible controller, clock or panel binding")
    if (config["environment"].get("network_mode") != "no-network"
            or any(config["agent"].get(k) != v for k, v in game_network.policy(task).items())):
        raise ValueError(f"{task.name}: only the isolated practice service is allowed")
    hooks = config["verifier"]["collect"]
    if [h["service"] for h in hooks] != ["rcb_monitor", "main", "sim"]:
        raise ValueError(f"{task.name}: invalid practice collection order")
    validate_sim_hook(task, hooks[-1])
    if config["artifacts"][1:] != [
        {"source": "/data/final.json", "destination": "data/practice.json", "service": "sim"},
        "/app/output/",
    ]:
        raise ValueError(f"{task.name}: invalid practice or submission artifacts")
    for file, expected in _bindings(schema_file.parent, ROOT).items():
        copied, errors = files_image.copied_from(task / file, index=images)
        if errors or copied != expected:
            raise ValueError(f"{task.name}: unexpected program assets in {file}: {errors}")
    return task / "environment/sim/instance.json"


def _bindings(base, root):
    paths = {}
    for dockerfile, dest, names in (
        ("environment/Dockerfile", "/app", ["game_client.py", "controller-requirements.txt"]),
        ("environment/sim/Dockerfile", "/srv", ["practice.py", "adapter.py", "level0.toml"]),
        ("tests/Dockerfile", "/tests", ["grader.py", "adapter.py", "worker.py", "level0.toml",
                                      "level2.toml", "metric_rules.py", "replay.py"]),
    ):
        mapping = {dest + "/" + name: base / name for name in names}
        if dest == "/app":
            mapping["/app/service_connection.py"] = root / "shared/connection/service_connection.py"
        else:
            mapping[dest + "/contracts.py"] = root / "game_first_exam/runtime/contracts.py"
            mapping["/requirements.txt"] = base / "requirements.txt"
            for p in (base / "native").rglob("*"):
                if p.is_file() and "__pycache__" not in p.parts:
                    mapping[dest + "/" + str(p.relative_to(base))] = p
        if dest == "/tests":
            mapping["/tests/recording.py"] = root / "game_first_exam/runtime/recording.py"
        if dest != "/srv":
            for p in (base / "public").rglob("*.py"):
                mapping["/usr/local/lib/python3.12/site-packages/" + str(p.relative_to(base / "public"))] = p
        paths[dockerfile] = mapping
    return paths
