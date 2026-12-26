"""Collected files with an isolated native practice service and deferred multiplayer grading."""


def cutoff_note(bench, name, mode):
    from benchmark_tools.collected_files import cutoff_note as note
    return note(bench, name, mode)


def describe_interface(instance, mode):
    from benchmark_tools.collected_files import describe_interface as describe
    return describe(instance, mode)


def validate_instance(value, schema):
    from submissions.submission_config import validate_instance as validate
    return validate(value)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    import json
    import yaml
    from game_registry import ROOT

    task, config, instance = exam
    if (exam.mode != "standard" or config["metadata"]["protocol"] != schema.PROTOCOL
            or task.name != instance["env_id"] or config["agent"]["timeout_sec"] != 600
            or exam.agent_instructions.get("by_type") != {"coding": "instruction.md"}):
        raise ValueError("Invalid CodinGame authoring interface")
    hooks = config["verifier"]["collect"]
    if ([hook["service"] for hook in hooks] != ["rcb_monitor", "main", "sim"]
            or hooks[-1]["command"] != "python3 /opt/codingame/practice.py seal"):
        raise ValueError("Seal the monitor and stop the author before freezing")
    services = yaml.safe_load((task / "environment/docker-compose.yaml").read_text())["services"]
    if (set(services) != {"main", "sim", "rcb_monitor"}
            or services["sim"]["command"] != "python3 /opt/codingame/practice.py"
            or hooks[1]["command"] != "kill -9 -1 2>/dev/null; exit 0"
            or config["verifier"]["environment_mode"] != "separate"
            or config["verifier"]["network_mode"] != "no-network"):
        raise ValueError("Unexpected CodinGame service or verifier")
    for name in ("main", "sim"):
        if any(not v.startswith("rcb_") for v in services[name].get("volumes", [])):
            raise ValueError("No shared author or simulator mounts")
    first = (task / "environment/sim/Dockerfile").read_text().splitlines()[0]
    if first != f"FROM local/codingame-{exam.family}:{instance['engine_commit']}":
        raise ValueError("Wrong practice referee revision")
    game = schema_file.parent
    family = json.loads((game / "exams.json").read_text())[exam.family]
    track = json.loads((game / "tracks.json").read_text())[instance["track"]]
    if (exam.family not in track["games"] or instance["engine_commit"] != family["revision"]
            or instance["seed"] != family.get("practice_seed", 0)):
        raise ValueError("Regenerate the CodinGame catalog and frozen tasks")
    runtime = ROOT / "game_first_exam/runtime"
    expected = {f"/tests/{f}.py": runtime / "submissions" / f"{f}.py"
                for f in ("submission_config", "submission_grade", "sandbox")}
    expected.update({f"/tests/{f}.py": runtime / f"{f}.py" for f in ("config_schema", "reducers")})
    expected.update({"/tests/" + f: game / f for f in ("adapter.py", "instance_schema.py", "catalog.json")})
    main = {"/opt/practice-client.py": game / "practice_client.py"}
    manual = game / "manuals" / (exam.family + ".md")
    if manual.exists():
        main["/app/manual.md"] = manual
    sim = {"/opt/codingame/" + f: game / f
           for f in ("practice.py", "match.py", "seat.py", "baseline.py", "legacy_match.py")}
    for folder, bindings in (("environment", main), ("environment/sim", sim), ("tests", expected)):
        copied, errors = files_image.copied_from(task / folder / "Dockerfile", index=images)
        if errors or copied != bindings:
            raise ValueError(f"Incorrect {folder} bindings for {exam.name}: {errors}")
    return task / "environment/instance.json"
