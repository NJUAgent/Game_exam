"""TAG-specific assembly checks on top of the standard live client contract."""


def validate_instance(value, schema):
    # This hook is also exercised in a standalone, stdlib-only verifier layout.
    from config_schema import validate_instance
    return validate_instance(value)


def describe_interface(instance, mode):
    from benchmark_tools import client_exam
    if mode != "standard":
        raise ValueError("TAG supports only standard live play")
    return client_exam.describe_interface(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools import client_exam

    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    task, config, instance = exam
    if (config["metadata"].get("monitor_start_after") != "sim"
            or config["agent"]["timeout_sec"] != (1800 if instance["benchmark"] == "lawn-and-order" else 600)):
        raise ValueError(f"{task.name}: invalid TAG startup or session budget")
    tag = schema_file.parent.parent / "tabletopgames"
    bindings = {
        "environment/sim/Dockerfile": {
            "/tag/TagBridge.java": tag / "TagBridge.java",
            **{"/srv/" + name: tag / name for name in (
                "tag_adapter.py", "tag_server.py", "tag_schema.py", "tag_metrics.py",
                "tag-display.sh", "requirements.txt")},
        },
        "tests/Dockerfile": {"/tests/" + name: tag / name for name in ("tag_schema.py", "tag_metrics.py")},
    }
    for file, expected in bindings.items():
        copied, errors = files_image.copied_from(task / file, index=images)
        if errors or any(copied.get(target) != source for target, source in expected.items()):
            raise ValueError(f"{task.name}: missing/stale TAG binding in {file}: {errors}")
    return mirror
