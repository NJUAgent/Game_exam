"""Ephemeral prompt and I/O fixtures. Neither is a registered or runnable Exam."""
import json
import shutil

import task_conventions as tc
from game_exams import load_exam


def _copy(root, name, routes):
    source = tc.task_dir(name)
    task = root / name
    if not task.exists():
        shutil.copytree(source, task)
        (task / "instructions").mkdir(exist_ok=True)
        with (task / "task.toml").open("a") as config:
            config.write("\n[metadata.agent_instructions.by_type]\ncoding = \"instruction.md\"\n")
            for kind, text in routes.items():
                path = f"instructions/{kind}.md"
                (task / path).write_text(text + "\n")
                config.write(f'{kind} = "{path}"\n')
    return task


def image_prompt(root):
    # Exercise the existing RGB contract with a temporary prompt, without
    # changing the bundled Exam or enabling VLM evaluation on the default task.
    task = _copy(root, "crafter-survival-i01-standard", {"direct_vlm": "Choose a visible action."})
    tc.normalize(task)
    return task


def canvas_exam(root):
    # A test-only interface for the agent, lock and delivery tests. No engine runs.
    task = _copy(root, "crafter-survival-i01-standard", {
        "cua": "Return one JSON action.",
        "cua_viewer": "Click Finish to stop.",
    })
    instruction = task / "instruction.md"
    footer = instruction.read_text().split("## External material\n", 1)[1]
    instruction.write_text("Use coding-agent tools.\n\n## External material\n" + footer)
    path = task / "tests/instance.json"
    instance = json.loads(path.read_text())
    instance["capabilities"]["action_mode"] = "text"
    instance["engine_clock"] = "native-wall-clock"
    instance["observation_profile"] = "canvas-rgb-v1"
    instance["metric_spec"].update(primary="native_score", reducer="family_macro", reducer_version="1.0.0")
    for location in (path, task / "environment/sim/instance.json"):
        location.write_text(json.dumps(instance))
    tc.normalize(task)
    return load_exam(task)
