from pathlib import Path
import runpy

shared = Path(__file__).with_name("ale_schema.py")
if not shared.is_file():
    shared = shared.parent.parent / "ale/ale_schema.py"
globals().update({k: v for k, v in runpy.run_path(str(shared)).items() if k.isupper() or k == "validate_flavor"})

BENCHMARK = "breakout"
ENV_ID = "ALE/Breakout-v5"
TASKS = {
    "volley": (0, 0, 65, 11, "cd17ca9fb1e117c1f49fdf9fe5c1cbe998bf21fd58590fc3753a2e10b13091ee"),
    "tunnel": (0, 0, 120, 13, "cbc3df4ac4dbb46eec934217c336516922be63386cd56626fd3ed48b7b1d2971"),
    "expert-paddle": (12, 1, 160, 13, "796362c5a19f8e485848f0e4153788827658c71f7d4c3ca86744c32ca8b1e155"),
}
ACTIONS = {"NOOP", "FIRE", "LEFT", "RIGHT"}


def validate(instance):
    validate_flavor(instance, ENV_ID, TASKS, ACTIONS)
