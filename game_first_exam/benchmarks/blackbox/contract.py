"""Extend the shared client contract with the pinned native RLP bindings."""
import hashlib


def cutoff_note(bench, name, mode):
    from benchmark_tools.client_exam import SESSION
    return SESSION


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools import client_exam

    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    if exam.mode != "standard" or exam.config["agent"]["timeout_sec"] != 900:
        raise ValueError("Black Box requires a 900-second standard episode")
    rlp = schema_file.parent.parent / "rlp"
    bindings = {
        "environment/sim/Dockerfile": ("/srv/puzzle_adapter.py", "/srv/requirements.txt", "/tmp/install-native.sh"),
        "tests/Dockerfile": ("/tests/puzzle_metrics.py",),
    }
    for filename, targets in bindings.items():
        copied, errors = files_image.copied_from(exam.path / filename, index=images)
        if errors or any(copied.get(t) != rlp / t.split("/")[-1] for t in targets):
            raise ValueError(f"{exam.name}: stale RLP binding in {filename}")
    archive = ("ADD --checksum=sha256:3a308bf33f13b65a8cc11193d9eb04e10061bffe4b04ee8d50360efe1e2b84c6 "
               f"https://codeload.github.com/ETH-DISCO/rlp/tar.gz/{exam.instance['engine_commit']} /tmp/rlp.tar.gz")
    if archive not in (mirror.parent / "Dockerfile").read_text().splitlines():
        raise ValueError("unrecognized RLP archive")
    controller = exam.path / "solution/controller.py"
    if exam.instance["interaction"] == "frozen":
        if (controller.is_symlink() or not controller.is_file()
                or hashlib.sha256(controller.read_bytes()).hexdigest() != exam.instance["controller_sha256"]):
            raise ValueError("controller digest mismatch")
    elif controller.exists():
        raise ValueError("unexpected frozen controller in an interactive task")
    return mirror
