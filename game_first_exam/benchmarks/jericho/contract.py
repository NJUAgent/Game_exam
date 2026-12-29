"""The standard client plus the story and read-only spectator service."""


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    from benchmark_tools import client_exam
    from files_image import copied_from

    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    recipe = mirror.with_name("Dockerfile")
    copied, _ = copied_from(recipe, index=images)
    if copied.get("/srv/live_server.py") != schema_file.with_name("live_server.py"):
        raise ValueError(f"{exam.name}: missing spectator service binding")
    rom = exam.instance["rom"]
    digest = exam.instance["rom_sha256"]
    if not any(line.startswith(f"ADD --checksum=sha256:{digest} https://") and line.endswith(f" /srv/{rom}")
               for line in recipe.read_text().splitlines()):
        raise ValueError(f"{exam.name}: missing frozen Jericho ROM binding")
    return mirror
