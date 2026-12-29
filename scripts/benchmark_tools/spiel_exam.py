"""Additional frozen OpenSpiel bindings for the three native board games."""
import files_image
from benchmark_tools import client_exam
from benchmark_tools.client_exam import describe_interface, validate_instance
from benchmark_tools.collected_files import CUTOFF_NOTE

CUTOFF_NOTES = {**client_exam.CUTOFF_NOTES, "controller": CUTOFF_NOTE}


def validate_layout(exam, schema, *, images, schema_file):
    if exam.mode != "standard" or exam.agent_instructions != {"by_type": {"coding": "instruction.md"}}:
        raise ValueError(f"{exam.name}: expected a coding-only OpenSpiel exam")
    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    shared = schema_file.parent.parent / "open_spiel"
    for recipe, dest, files in (
        ("environment/sim/Dockerfile", "/srv/", ("spiel_adapter.py", "spiel_server.py", "opponent.py", "requirements.txt")),
        ("tests/Dockerfile", "/tests/", ("spiel_metrics.py",)),
    ):
        copied, errors = files_image.copied_from(exam.path / recipe, index=images)
        if errors or any(copied.get(dest + name) != shared / name for name in files):
            raise ValueError(f"{exam.name}: missing or stale OpenSpiel binding in {recipe}")
    return mirror
