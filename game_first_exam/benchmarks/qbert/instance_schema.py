from pathlib import Path
import runpy

shared = Path(__file__).with_name("ale_schema.py")
if not shared.is_file():
    shared = shared.parent.parent / "ale/ale_schema.py"
globals().update({k: v for k, v in runpy.run_path(str(shared)).items() if k.isupper() or k == "validate_flavor"})

BENCHMARK = "qbert"
ENV_ID = "ALE/Qbert-v5"
TASKS = {
    "pyramid": (0, 0, 7000, 11, "f442717785d45c0dce5667d54b02f3a1977a217346152ca59a5f6b348a62db0f"),
    "board-clear": (0, 0, 4000, 13, "cb78d6a2cfbd01a1991a46ee315635d541eab5a0788cc923bb0192243817b2f8"),
    "expert-hops": (0, 1, 3800, 17, "b154df53263ae4571a74a71789f8b0c917c9eaee439f79a38dcf6e79f92d9663"),
}
ACTIONS = {"NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN"}


def validate(instance):
    validate_flavor(instance, ENV_ID, TASKS, ACTIONS)
