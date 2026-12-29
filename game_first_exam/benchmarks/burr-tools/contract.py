"""Host checks for the standard BurrTools client and native files."""
from benchmark_tools.client_exam import CUTOFF_NOTES, describe_interface, validate_instance


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools import client_exam

    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    task, config, instance = exam
    metadata = config["metadata"]
    if (exam.mode != "standard" or config["agent"]["timeout_sec"] != 600
            or metadata.get("agent_instructions") != {"by_type": {"coding": "instruction.md"}}
            or metadata.get("instruction_selection", {}).get("agent_type", "") not in ("", "coding")):
        raise ValueError(f"{task.name}: invalid BurrTools coding interface or budget")
    required = {'environment/sim/Dockerfile': {'/srv/metric_rules.py': 'metric_rules.py',
                                    '/srv/requirements.txt': 'requirements.txt'},
     'tests/Dockerfile': {'/tests/metric_rules.py': 'metric_rules.py'}}
    if instance["family"] == "turning-disassembly":
        required["environment/Dockerfile"] = {"/app/burr_tools_client.py": "burr_tools_client.py"}
        required["environment/sim/Dockerfile"]["/srv/turning_server.py"] = "turning_server.py"
        if "command: python3 /srv/turning_server.py" not in (task / "environment/docker-compose.yaml").read_text():
            raise ValueError("missing rotation check service")
    for path, bindings in required.items():
        copied, _ = files_image.copied_from(task / path, index=images)
        for target, source in bindings.items():
            if copied.get(target) != schema_file.with_name(source):
                raise ValueError(f"{task.name}: missing native binding for {target}")
    return mirror
