"""Host bindings for the pinned FLE bridge and its separate grader."""

CUTOFF_NOTES = {"collection": (
    "Planning, tool calls and native execution share this hour. Check `time_left_s` in the public "
    "observation. At cutoff no new submission is accepted. An admitted program may finish under its "
    "original execution limit. The two unattended production tests run after control ends.")}


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools.client_exam import validate_layout as validate
    from benchmark_tools.collection import SEAL_COMMAND
    task, config, instance = exam
    if (exam.mode != "standard" or config["agent"]["timeout_sec"] != 3600
            or config["metadata"].get("monitor_start_after") != "sim"
            or config["metadata"].get("agent_instructions", {}).get("by_type") != {
                "coding": "instruction.md", "direct_llm": "instructions/direct_llm.md"}):
        raise ValueError("Factorio requires the frozen one-hour dual-mode policy")
    if not config["verifier"]["collect"][-1]["command"].endswith(SEAL_COMMAND):
        raise ValueError("The FLE episode must be sealed before grading")
    for dockerfile in ("environment/engine/Dockerfile", "tests/Dockerfile"):
        if (task / dockerfile).read_text().splitlines()[0] != f"FROM game-exam-fle:{schema.SOURCE_COMMIT}":
            raise ValueError("Factorio engine and verifier must use the pinned FLE revision")
    compose = (task / "environment/docker-compose.yaml").read_text()
    if (f'FLE_ENV_ID: {instance["env_id"]}\n' not in compose or "rcb_limits:/run/session-clock:ro" not in compose
            or "FLE_SCENARIO: default_lab_scenario" not in compose or 'FLE_NUM_AGENTS: "1"' not in compose):
        raise ValueError("Wrong Factorio bridge, scenario or session clock")
    for dockerfile, dest, files in [
        ("environment/Dockerfile", "/opt", ["fle_client.py"]),
        ("environment/engine/Dockerfile", "/opt/fle", ["window_probe.py", "factory_test.lua"]),
        ("environment/sim/Dockerfile", "/srv",
         ["repl_source.py", "metric_rules.py", "fle_client.py", "factory_video.py", "session_clock.py"]),
        ("tests/Dockerfile", "/tests", ["verify.py", "repl_source.py"]),
    ]:
        copied, errors = files_image.copied_from(task / dockerfile, index=images)
        if errors or any(copied.get(f"{dest}/{name}") != schema_file.with_name(name) for name in files):
            raise ValueError(f"Unbound Factorio source in {dockerfile}")
    return validate(exam, schema, images=images, schema_file=schema_file)
