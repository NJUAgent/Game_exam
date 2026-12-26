"""The practice service has no submission endpoint. Harbor collects one bot per trial."""
import hashlib
import json

from benchmark_tools.client_exam import validate_instance
from benchmark_tools.collected_files import cutoff_note
from benchmark_tools.collection import validate_sim_hook


def describe_interface(instance, mode):
    from game_exams import instance_interface

    view = instance_interface(instance, mode)
    view.update(protocol=instance["program_protocol"], action_method="save",
                action_mode="file", timing="wall-clock-development")
    return view


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from game_registry import ROOT

    task, config, instance = exam
    metadata = config["metadata"]
    if (exam.mode != "standard" or metadata.get("protocol") != schema.PROGRAM
            or metadata.get("agent_instructions") != {"by_type": {"coding": "instruction.md"}}
            or config["agent"]["timeout_sec"] != instance["development_s"]):
        raise ValueError(f"{task.name}: invalid Conquest interface or development budget")
    collectors = config["verifier"]["collect"]
    if [item["service"] for item in collectors] != ["rcb_monitor", "main", "sim"]:
        raise ValueError(f"{task.name}: seal monitor and stop main before closing practice")
    validate_sim_hook(task, collectors[-1])
    practice = {"source": "/data/final.json", "destination": "data/practice-final.json", "service": "sim"}
    log = {"source": "/data/practice.jsonl", "service": "sim"}
    if any(item not in config["artifacts"] for item in (practice, log, "/app/output/")):
        raise ValueError(f"{task.name}: missing practice or submission evidence")

    image = files_image.image("conquest-files").split("@sha256:")[-1]
    initial = json.dumps([instance["official_seeds"], instance["entrants"], image]).encode()
    if instance["initial_state_sha256"] != hashlib.sha256(initial).hexdigest():
        raise ValueError(f"{task.name}: schedule and engine release disagree")

    root = schema_file.parent
    release = json.loads((root / "SOURCE.json").read_bytes())
    if files_image.sha256(root / "package-lock.json") != release["npm_sha256"]:
        raise ValueError("Conquest dependency lock differs from SOURCE.json")
    kit = {"/app/kit/" + name: root / "kit" / name for name in ("starter.js", "practice.py")}
    kit["/app/kit/service_connection.py"] = ROOT / "shared/connection/service_connection.py"
    paths = {"environment/Dockerfile": kit}
    common = ["adapter.py", "instance_schema.py", "package.json", "package-lock.json",
              "SOURCE.json", "kit/starter.js"]
    common += [str(p.relative_to(root)) for p in (root / "native").rglob("*") if p.is_file()]
    for file, prefix, extra in (
        ("environment/sim/Dockerfile", "/srv/", ["practice.py", "practice_bot.js"]),
        ("tests/Dockerfile", "/tests/", ["grader.py", "metric_rules.py", "event.py", "render.py",
                                        "match.py", "ReplayFrames.java", "replay.py", "replay.html.in"]),
    ):
        paths[file] = {prefix + name: root / name for name in common + extra}
    for file, expected in paths.items():
        copied, errors = files_image.copied_from(task / file, index=images)
        if (errors or (file == "environment/Dockerfile" and copied != kit)
                or any(copied.get(k) != source for k, source in expected.items())):
            raise ValueError(f"{task.name}: unexpected Conquest bindings in {file}: {errors}")
    return task / "environment/sim/instance.json"
