"""Bind the two native program-submission interfaces to the Game Exam registry."""
import hashlib
import json
from pathlib import Path

BENCHMARK = Path(__file__).resolve().parent


def describe_interface(instance, mode):
    from game_exams import instance_interface
    return instance_interface(instance, mode)


def validate_instance(value, schema):
    from config_schema import COMMON, HASH, mapping
    mapping(value, COMMON | schema.FIELDS, label="Soccer Arena instance")
    for key in ("initial_state_sha256", "practice_opponent_sha256"):
        if not isinstance(value[key], str) or not HASH.fullmatch(value[key]):
            raise ValueError(f"invalid Soccer Arena digest: {key}")
    schema.validate(value)
    return value


def cutoff_note(bench, name, mode):
    if mode == "realtime":
        return ("The native match starts with your agent session and keeps running while you work. "
                "Use `arena-live status` for the match clock. Submit live updates before full time.")
    return ("Save `/app/output/submission/brain.js` before you finish. The file is sealed at session end "
            "or timeout. Formal matches follow development. Check `time_left_s` and `deadline_utc` "
            "in `/run/rcb-limits/usage.json` for your remaining development time.")


def validate_layout(exam, schema, *, images, schema_file):
    import files_image

    task, config, instance = exam
    live = instance["family"] == "vs-baseline"
    meta = config["metadata"]
    if (exam.mode != ("realtime" if live else "standard")
            or meta.get("protocol") != instance["protocol"]
            or meta.get("agent_instructions") != {"by_type": {"coding": "instruction.md"}}
            or config["agent"]["timeout_sec"] != instance["development_s"]
            or config["agent"]["network_mode"] not in ("public", "no-network")
            or [item["service"] for item in config["verifier"]["collect"]] != ["rcb_monitor", "main"]):
        raise ValueError(f"{task.name}: invalid Soccer Arena task configuration")
    source = BENCHMARK / "SOURCE.json"
    for path, digest in {
        "SOURCE.json": instance["initial_state_sha256"],
        "kit/fixed_opponent.js": instance["practice_opponent_sha256"],
        **json.loads(source.read_text())["native"],
    }.items():
        if hashlib.sha256((BENCHMARK / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{task.name}: changed Soccer Arena source {path}")
    expected = {
        "environment/Dockerfile": {"/app/soccer/" + f: BENCHMARK / f for f in
             ("package.json", "adapter.js", "play.js", "kit/practice", "kit/ARENA_BRAIN_API.md", "kit/fixed_opponent.js",
              "native/server/arena/match.js", "native/roster.json")},
        "tests/Dockerfile": {"/tests/" + f: BENCHMARK / f for f in
             ("development_grader.py", "instance_schema.py")},
    }
    if live:
        expected["environment/Dockerfile"] = {
            "/usr/local/bin/arena-live": BENCHMARK / "kit/arena-live",
            "/app/soccer/kit/ARENA_BRAIN_API.md": BENCHMARK / "kit/ARENA_BRAIN_API.md",
        }
    for file, bindings in expected.items():
        actual, errors = files_image.copied_from(task / file, index=images)
        if (errors or any(actual.get(dest) != src for dest, src in bindings.items())
                or (live and file == "environment/Dockerfile" and actual != bindings)):
            raise ValueError(f"{task.name}: stale frozen bindings in {file}: {errors}")
    return task / "environment/instance.json"
