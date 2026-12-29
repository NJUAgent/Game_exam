"""Host assembly checks for the three isolated controller submissions."""
from pathlib import Path

SHARED = Path(__file__).resolve().parents[2] / "game_first_exam/benchmarks/ale"
SIM_ARTIFACTS = {f"/data/{name}" for name in ("final.json", "attempts/", "best-of-three.json")}
REPORT_SOURCES = tuple(SHARED / name for name in (
    "ale_schema.py", "ale_metrics.py", "ale_adapter.py", "attempt_relay.py",
    "attempt_grade.py", "worker.py", "submit.py",
))

def cutoff_note(bench, name, mode):
    return ("Writing, revising, waiting and running all three submissions share one wall-clock budget. "
            "Use `/run/rcb-limits/usage.json` in the authoring container for a conservative session deadline. "
            "In a controller, `time_left_s` counts the remaining shared time from the start of the attempt, "
            "including emulator initialization. At cutoff the current episode is scored as it stands; "
            "earlier verified scores still count.")


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from game_exams import instance_interface
    return dict(instance_interface(instance, mode), action_method="submit_controller",
                evaluation=instance["evaluation"], attempts=3, session_seconds=1200)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    import yaml
    from benchmark_tools import client_exam
    from game_registry import ROOT

    task, config, _ = exam
    metadata = config["metadata"]
    if (exam.mode != "standard" or metadata.get("evaluation") != schema.EVALUATION
            or metadata.get("session_clock") != "agent-phase" or config["agent"]["timeout_sec"] != 1200
            or exam.agent_instructions != {"by_type": {"coding": "instruction.md"}}):
        raise ValueError(f"{task.name}: invalid controller session contract")
    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    services = yaml.safe_load((task / "environment/docker-compose.yaml").read_bytes())["services"]
    if (services.keys() != {"main", "sim", "rcb_monitor", *schema.EXTRA_AGENT_SERVICES}
            or services["sim"].get("command") != "python3 /srv/attempt_relay.py"
            or services["sim"].get("volumes") != ["rcb_observe:/run/rcb-observe:ro"]):
        raise ValueError("invalid controller service layout")
    for worker in schema.EXTRA_AGENT_SERVICES:
        spec = services[worker]
        if (spec.get("build") != {"context": "worker", "dockerfile": "Dockerfile"}
                or spec.get("user") != "65534:65534" or spec.get("read_only") is not True
                or spec.get("cap_drop") != ["ALL"]
                or spec.get("tmpfs") != ["/tmp:rw,nosuid,nodev,size=64m"]
                or spec.get("volumes") != ["rcb_observe:/run/rcb-observe:ro"]
                or spec.keys() - {"build", "user", "read_only", "cap_drop", "tmpfs",
                                  "volumes", "networks", "cpus", "mem_limit", "pids_limit"}):
            raise ValueError(f"{worker}: invalid isolated controller service")
    if {a["source"] for a in config["artifacts"] if isinstance(a, dict) and a["service"] == "sim"} != SIM_ARTIFACTS:
        raise ValueError("missing controller evidence collection")
    for folder, dest, names in (
        ("environment", "/app", ("submit.py",)),
        ("environment/sim", "/srv", ("attempt_relay.py", "ale_adapter.py", "ale_schema.py", "ale_metrics.py",
                                     "requirements.txt", "submit.py", "grade.py", "metric_rules.py")),
        ("environment/worker", "/app", ("worker.py", "submit.py", "game_client.py", "service_connection.py")),
        ("tests", "/tests", ("attempt_grade.py", "ale_metrics.py", "ale_schema.py", "submit.py")),
    ):
        bindings, errors = files_image.copied_from(task / folder / "Dockerfile", index=images)
        origins = {"metric_rules.py": schema_file.parent, "grade.py": ROOT / "game_first_exam/runtime",
                   "game_client.py": ROOT / "game_first_exam/runtime",
                   "service_connection.py": ROOT / "shared/connection"}
        if errors or any(bindings.get(f"{dest}/{name}") != origins.get(name, SHARED) / name for name in names):
            raise ValueError(f"{task.name}: invalid controller binding in {folder}")
    return mirror
