from pathlib import Path
import runpy

shared = Path(__file__).with_name("ale_schema.py")
if not shared.is_file():
    shared = shared.parent.parent / "ale/ale_schema.py"
globals().update({k: v for k, v in runpy.run_path(str(shared)).items() if k.isupper() or k == "validate_flavor"})

BENCHMARK = "seaquest"
ENV_ID = "ALE/Seaquest-v5"
TASKS = {
    "patrol": (0, 0, 1500, 11, "567705ba068ebf8ff7c8fa2b34ec030be75c908390afa88f5cff4e1ef96d2ca0"),
    "rescue": (0, 0, 1200, 13, "59b54c03acd524cd3f1b4dad30686ed9cd1d09088b2765f2016bb20f1c18106a"),
    "expert-dive": (0, 1, 1100, 17, "f07d0a3a0c04b423048ef6bb1d232e01ccf0213532811d93c2c10c2fc7755a72"),
}
DIRECTIONS = {"UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT", "DOWNRIGHT", "DOWNLEFT"}
ACTIONS = {"NOOP", "FIRE"} | DIRECTIONS | {direction + "FIRE" for direction in DIRECTIONS}


def validate(instance):
    validate_flavor(instance, ENV_ID, TASKS, ACTIONS)
