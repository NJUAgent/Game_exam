"""Precommit one private schedule, then launch one nine-question Screeps round."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[3]
TASKS = ROOT / "game_first_exam/tasks"
SUITE = "screeps-exam"
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
PACKAGES = {row["name"]: row["family"] for row in PLAN["tasks"]}
ROOMS_BY_TASK = {name: json.loads((TASKS / "screeps" / name / "tests/instance.json").read_bytes())["env_id"]
                 for name in PACKAGES}
VARIANTS = {name: room for name, room in ROOMS_BY_TASK.items() if room.startswith("D4-")}
QUESTIONS = {name: family for name, family in PACKAGES.items() if name not in VARIANTS}
QUESTIONS["D4"] = "allocate"
ATTEMPTS = 3
ROUNDS = (1, 2, 3)


def new_schedule():
    rng = secrets.SystemRandom()
    return {"version": PLAN["version"], "salt": secrets.token_hex(32),
            "transport": rng.sample(ROUNDS, 3), "allocation": rng.sample(ROUNDS, 3),
            "layouts": rng.sample(sorted(VARIANTS.values()), 3)}


def commitment(schedule):
    expected = {"version", "salt", "transport", "allocation", "layouts"}
    if (set(schedule) != expected or schedule["version"] != PLAN["version"]
            or not isinstance(schedule["salt"], str) or len(schedule["salt"]) != 64
            or len(bytes.fromhex(schedule["salt"])) != 32
            or set(VARIANTS.values()) != {"D4-1", "D4-2", "D4-3"}
            or sorted(schedule["layouts"]) != sorted(VARIANTS.values())):
        raise ValueError("invalid Screeps schedule")
    for key in ("transport", "allocation"):
        values = schedule[key]
        if any(type(x) is not int for x in values) or sorted(values) != list(ROUNDS):
            raise ValueError("expected a permutation of the three assignments")
    return hashlib.sha256(json.dumps(schedule, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def selection(schedule, turn):
    commitment(schedule)
    if type(turn) is not int or turn not in ROUNDS:
        raise ValueError("invalid round")
    selected = {}
    for task, room in ROOMS_BY_TASK.items():
        if task in VARIANTS:
            if room != schedule["layouts"][turn - 1]:
                continue
            order = schedule["allocation"][turn - 1]
        elif room == "S3-1":
            order = schedule["transport"][turn - 1]
        else:
            order = 0
        selected[task] = order
    if len(selected) != 9:
        raise ValueError("invalid round size")
    return selected


def launch(schedule, turn, args, only):
    digest = commitment(schedule)
    chosen = selection(schedule, turn)
    if only and (len(only) != len(set(only)) or not set(only) <= chosen.keys()):
        raise ValueError("select only missing packages from the same round")
    env = dict(os.environ, EFE_ROOT=str(ROOT))
    cmd = [sys.executable, str(ROOT / "scripts/efe.py"), "run", "--game-suite", SUITE, "--standard"]
    for name, number in chosen.items():
        if only and name not in only:
            continue
        room = ROOMS_BY_TASK[name]
        env["SCREEPS_" + room.replace("-", "")] = f"{digest}:{turn}:{room}:{number}"
        cmd += ["-i", name]
    # Only the sim service consumes its own ticket via Compose interpolation.
    cmd += ["--plugin", "game_harbor:GameRecords", *args, "-k", "1"]
    return subprocess.call(cmd, env=env, cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create", action="store_true")
    mode.add_argument("--round", type=int, choices=ROUNDS)
    parser.add_argument("--only", action="append", help="supplement a missing package in this round")
    parser.add_argument("harbor", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if ROOT in args.plan.resolve().parents:
        parser.error("keep private schedules outside the checkout")
    if args.create:
        if args.harbor or args.only:
            parser.error("schedule creation takes no task or agent options")
        schedule = new_schedule()
        with open(args.plan, "x", encoding="utf-8", opener=lambda path, flags: os.open(path, flags, 0o600)) as fp:
            json.dump(schedule, fp, indent=2)
        print(commitment(schedule))
        return 0
    if not args.harbor or args.harbor[0] != "--":
        parser.error("use -- followed by Harbor options, or -- --list to preview")
    schedule = json.loads(args.plan.read_bytes())
    print("Screeps schedule SHA-256", commitment(schedule), flush=True)
    return launch(schedule, args.round, args.harbor[1:], args.only)


if __name__ == "__main__":
    raise SystemExit(main())
