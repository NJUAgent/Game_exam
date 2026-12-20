"""Replay frozen reference actions against the installed native simulator."""
from pathlib import Path
import argparse
import json
import re
import sys


def run(task, adapter, validate, assets):
    data = json.loads((task / "tests/instance.json").read_text())
    assert data == json.loads((task / "environment/sim/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    engine = adapter(data, assets)
    try:
        assert not engine.success()
        assert engine.fingerprint() == data["initial_state_sha256"]
        schema = engine.spec()["action_schema"]
        steps = 0
        for steps, command in enumerate(actions, 1):
            assert steps <= data["max_steps"]
            assert len(command) <= schema["max_length"]
            if "enum" in schema:
                assert command in schema["enum"]
            else:
                assert re.fullmatch(schema["pattern"], command)
            event = engine.step(command)
            if event.terminated or event.truncated:
                break
        metrics = engine.metrics()
        assert engine.success(), (task.name, metrics)
        assert metrics[data["metric_spec"]["primary"]] == 1
        validate({"success": True, "metrics": metrics, "sim_error": False}, data)
        print(json.dumps({"task": task.name, "steps": steps, "metrics": metrics}), flush=True)
    finally:
        engine.close()


def main():
    here = Path(__file__).resolve()
    name, root = here.parent.name, here.parents[3]
    sys.path[:0] = [str(root / "runtime"), str(root / "benchmarks" / name)]
    from adapter import Adapter
    from metric_rules import validate_metrics

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pattern", nargs="?", default="*-standard")
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    tasks = sorted((root / "tasks" / name).glob(args.pattern))
    if not tasks:
        parser.error("The supplied pattern matched no tasks")
    for item in tasks:
        run(item, Adapter, validate_metrics, args.assets)


if __name__ == "__main__":
    main()
