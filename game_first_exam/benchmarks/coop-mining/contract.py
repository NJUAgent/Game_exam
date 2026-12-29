"""Host-only bindings for the frozen Melting Pot simulator."""


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools import client_exam
    return client_exam.describe_interface(instance, mode)


def cutoff_note(bench, name, mode):
    from benchmark_tools.client_exam import SESSION
    return SESSION


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools import client_exam

    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    task, config, _ = exam
    metadata = config["metadata"]
    if exam.mode != "standard" or config["agent"]["timeout_sec"] != 3600:
        raise ValueError(f"{task.name}: expected a 3600-second standard Coop Mining task")
    if (metadata.get("agent_instructions") != {"by_type": {"coding": "instruction.md"}}
            or metadata.get("instruction_selection", {}).get("agent_type", "") not in ("", "coding")):
        raise ValueError(f"{task.name}: Coop Mining requires the coding interface")
    if "instruction_selection" not in metadata and config["agent"] != {"timeout_sec": 3600, "network_mode": "public"}:
        raise ValueError(f"{task.name}: expected an unstaged public source task")

    dockerfile = task / "environment/sim/Dockerfile"
    copied, _ = files_image.copied_from(dockerfile, index=images)
    if copied.get("/srv/requirements.txt") != schema_file.parents[1] / "meltingpot/requirements.txt":
        raise ValueError(f"{task.name}: missing frozen Melting Pot requirements")
    archives = [
        "ADD --checksum=sha256:4b8cf47977306edde7f226b18027809668476778da47369f0bc9999a41b28e83 "
        f"https://codeload.github.com/google-deepmind/meltingpot/tar.gz/{schema.ENGINE_COMMIT} /tmp/source.tar.gz",
        "ADD --checksum=sha256:12b366231efa2f5f27876e823aaaa105d71a4febe6e1e1592a6b4c9ba4162b77 "
        "https://storage.googleapis.com/dm-meltingpot/meltingpot-assets-2.0.0.tar.gz /tmp/assets.tar.gz",
    ]
    text = dockerfile.read_text()
    if ([line for line in text.splitlines() if line.startswith("ADD ")] != archives
            or "'assets/saved_models/coop_mining/puppet_0/*'" not in text
            or "COPY --from=upstream /upstream/meltingpot /opt/meltingpot/meltingpot" not in text):
        raise ValueError(f"{task.name}: incorrect Melting Pot source or policy asset")
    return mirror
