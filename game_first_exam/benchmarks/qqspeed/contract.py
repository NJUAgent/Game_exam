"""Host contract for a practice session followed by a sealed program submission."""

from benchmark_tools.client_exam import validate_instance
from benchmark_tools.collection import validate_sim_hook
from game_exams import instance_interface
from game_registry import ROOT
from qqspeed_clock import PLUGIN as JOB_PLUGIN

import files_image

REQUIRES_RESTRICTED = True


def describe_interface(instance, mode):
    if mode != "standard":
        raise ValueError("QQSpeed requires standard program submission")
    return dict(instance_interface(instance, mode), protocol=instance["program_protocol"],
                action_mode="program", action_method="submit", practice_method="step",
                input_hz=60, development_s=instance["development_s"])


def cutoff_note(bench, name, mode):
    return (
        "Harbor times development, practice and uploads together. Check remaining_s in spec(). "
        "The last accepted submission is sealed at agent exit or timeout. "
        + ("The four races use the same frozen submission after qualification."
           if "-arena-" in name else "The official run follows collection.")
    )


def validate_layout(exam, schema, *, images, schema_file):
    task, config, instance = exam
    if (config["metadata"].get("protocol") != exam.interface["protocol"]
            or config["metadata"].get("agent_instructions") != {"by_type": {"coding": "instruction.md"}}
            or config["agent"]["timeout_sec"] != instance["development_s"]):
        raise ValueError(f"{task.name}: incompatible program interface or development budget")
    hooks = config["verifier"]["collect"]
    if [h["service"] for h in hooks] != ["rcb_monitor", "main", "sim"]:
        raise ValueError(f"{task.name}: seal the monitor and stop the agent before racing")
    validate_sim_hook(task, hooks[-1])
    if hooks[-1]["timeout_sec"] < 1120 or "$i -lt 1100 " not in hooks[-1]["command"]:
        raise ValueError(f"{task.name}: collection must cover the official race and recording")

    runtime = ROOT / "game_first_exam/runtime"
    sources = {
        "environment/Dockerfile": {
            "/app/game_client.py": schema_file.with_name("game_client.py"),
            "/app/service_connection.py": ROOT / "shared/connection/service_connection.py",
        },
        "environment/sim/Dockerfile": {
            **{f"/srv/{f}": schema_file.with_name(f)
               for f in ["adapter.py", "instance_schema.py", *schema.SIM_FILES]},
            **{f"/srv/{f}.py": runtime / f"{f}.py" for f in ("contracts", "config_schema", "reducers")},
        },
        "tests/Dockerfile": {
            **{f"/tests/{f}.py": schema_file.with_name(f"{f}.py")
               for f in ("instance_schema", "metric_rules")},
            **{f"/tests/{f}.py": runtime / f"{f}.py" for f in ("grade", "config_schema", "reducers")},
        },
    }
    for file, expected in sources.items():
        copied, errors = files_image.copied_from(task / file, index=images)
        if errors or copied != expected:
            raise ValueError(f"{task.name}: incorrect file bindings in {file}: {errors}")
    return task / "environment/sim/instance.json"
