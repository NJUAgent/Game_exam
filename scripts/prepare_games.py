#!/usr/bin/env python3
"""Validate and stage game tasks as a native Harbor job config. Does not run agents."""

import argparse
import json
import sys
import tomllib
from pathlib import Path

import files_image
import monitor_image
import game_network
from shared_sim import prepare_shared_sims
from game_preflight import preflight, preflight_selection, required_images, validate_declaration
from game_exams import MergedSuite

ROOT = Path(__file__).resolve().parents[1]
__all__ = ["load_suite", "load_suite_index", "select_tasks", "preflight_selection", "prepare"]


def _read_index(path):
    try:
        suite = tomllib.loads(path.read_text(encoding="utf-8"))
        validate_declaration(suite)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    return suite


def load_suite_index(name):
    """Validate TOML and overlapping task declarations without opening task directories."""
    if name == "all":
        paths = sorted((ROOT / "configs/game_suites").glob("*.toml"))
        if not paths:
            raise ValueError("no game suites found")
        return MergedSuite(_read_index(path) for path in paths)
    path = Path(name)
    if not path.is_file():
        path = ROOT / "configs/game_suites" / f"{name}.toml"
    return _read_index(path)


def load_suite(name):
    """Preserve the complete preflight for CI, validation and existing callers."""
    suite = load_suite_index(name)
    return suite, preflight(suite)


def select_tasks(suite, benchmarks=(), families=()):
    for field, values in (("benchmark", benchmarks), ("family", families)):
        if set(values) - {row[field] for row in suite["tasks"]}:
            raise ValueError(f"unknown {field}")
    selected = [
        row
        for row in suite["tasks"]
        if (not benchmarks or row["benchmark"] in benchmarks) and (not families or row["family"] in families)
    ]
    if not selected:
        raise ValueError("no tasks selected")
    return selected


def prepare_images(suite, plans, selected):
    """Use the same image dependencies for a suite and standalone local exams."""
    if suite and selected == suite["tasks"]:
        names = suite["files_images"]  # Full preflight already checked exact equality.
    else:
        names = sorted(required_images({row["name"]: plans[row["name"]] for row in selected}))
    monitor_image.ensure()
    for name in names:
        files_image.build(name)
    prepare_shared_sims(plans, selected)


def prepare(suite, plans, selected, output, *, tamper=False, network=None, instruction_target=None, build_images=True):
    network = game_network.resolve(network)
    selected = list(selected)
    if not selected:
        raise ValueError("no tasks selected")
    output = Path(output).resolve()
    task_root = output.parent / (output.stem + ".tasks")
    if output.exists() or task_root.exists():
        raise ValueError("choose a new config path; prepared tasks must not be overwritten")
    if instruction_target is None:
        from game_instructions import DEFAULT, bound_types, target

        # A generic copy can only be used by Agents that accept the default body.
        required = bound_types()
        for row in selected:
            md = plans[row["name"]][1]["metadata"]
            if not md.get("instruction_sources_sha256"):
                continue
            routes = md["agent_instructions"]
            if routes.get("by_agent") or any(
                path != DEFAULT and key not in required for key, path in routes.get("by_type", {}).items()
            ):
                raise ValueError("select an agent with harbor run --game-suite before preparing alternate instructions")
            instruction_target = target(None)
    if build_images:
        prepare_images(suite, plans, selected)
    output.parent.mkdir(parents=True, exist_ok=True)
    task_root.mkdir()
    tasks = []
    for row in selected:
        task = game_network.stage(plans[row["name"]][0], task_root, network, tamper=tamper,
                                  instruction_target=instruction_target)
        tasks.append({"path": str(task), "source": row["benchmark"]})
    # Harbor owns job/model configuration, scheduling, logs, lock.json and result.json.
    # The caller layers a native agent config with -c (or explicitly overrides it with Harbor's CLI).
    config = {"schema_version": 2, "environment": {"import_path": game_network.DOCKER_ENV},
              "tasks": tasks, "n_samples": 1, "n_concurrent_trials": 1, "retry": {"max_retries": 0}}
    output.write_text(json.dumps(config, indent=2) + "\n")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", default="core")
    parser.add_argument("--benchmark", action="append", default=[])
    parser.add_argument("--family", action="append", default=[])
    parser.add_argument("--game-network", choices=game_network.MODES)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    suite = load_suite_index(args.suite)
    selected = select_tasks(suite, args.benchmark, args.family)
    full_check = args.validate_only and not (args.benchmark or args.family)
    plans = preflight(suite, None if full_check else selected)
    if args.validate_only:
        print(f"Validated {len(plans)} tasks; selected {len(selected)}; no evaluation launched")
        return 0
    if args.output is None:
        parser.error("--output is required unless --validate-only")
    path = prepare(suite, plans, selected, args.output, network=args.game_network)
    print(f"Prepared {len(selected)} tasks: {path}")
    print("Run with harbor run -c <config> -c configs/harbor/oracle.json --plugin game_harbor:GameRecords")
    return 0


if __name__ == "__main__":
    sys.exit(main())
