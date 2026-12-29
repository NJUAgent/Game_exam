"""Compute and check frozen Chess research fingerprints with the actual adapter."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "game_first_exam/runtime"
NATIVE = ROOT / "game_first_exam/benchmarks/chess"
RESEARCH = ROOT / "game_first_exam/benchmarks/chess-research"
TASKS = ROOT / "game_first_exam/tasks/chess-research"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def bindings():
    sys.path[:0] = [str(RUNTIME), str(RESEARCH), str(NATIVE)]
    module("metric_rules", NATIVE / "metric_rules.py")
    module("chess_native_metrics", NATIVE / "metric_rules.py")
    module("chess_native_adapter", NATIVE / "adapter.py")
    return module("research_adapter", RESEARCH / "adapter.py").Adapter


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--check", action="store_true", help="Check existing instance fingerprints")
    args = args.parse_args()
    adapter = bindings()
    for task in sorted(TASKS.glob("*/task.toml")):
        paths = [task.parent / "tests/instance.json", task.parent / "environment/sim/instance.json"]
        instance = json.loads(paths[0].read_text())
        if instance != json.loads(paths[1].read_text()):
            raise ValueError(f"instance files disagree in {task.parent.name}")
        game = adapter(instance)
        try:
            fingerprint = game.fingerprint()
        finally:
            game.close()
        if args.check and fingerprint != instance["initial_state_sha256"]:
            raise ValueError(f"wrong initial fingerprint in {task.parent.name}")
        if not args.check:
            instance["initial_state_sha256"] = fingerprint
            for path in paths:
                path.write_text(json.dumps(instance, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(task.parent.name, fingerprint)


if __name__ == "__main__":
    main()
