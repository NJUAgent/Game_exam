"""Train a FightingICE controller, then run a sealed GARNET tournament."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from fcntl import LOCK_EX, LOCK_NB, flock
from itertools import combinations
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory, mkdtemp

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

from arena_training import train
from arena_runtime import (
    HERE, RELEASES, docker, dump, install, load_native_profile, outside_checkout,
    controller_id, public_tables, run_match, sha, snapshot,
)
from competition_results import ARENA_PROFILE, CHARACTER, verify_evidence
from game_schemas import load_contract
from instance_schema import TASK, validate
from author_grade import grade


def schedule(names):
    if (len(names) < 2 or len(set(names)) != len(names)
            or any(name == "keyboard" or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name) for name in names)):
        raise ValueError("supply at least two distinct lowercase tournament names excluding keyboard")
    return [
        dict(track="rushdown", league="arena", character=CHARACTER, p1=p1, p2=p2, game=number)
        for number, (a, b) in enumerate(combinations(sorted(names), 2), 1)
        for p1, p2 in ((a, b), (b, a))
    ]


def report(rows, results, models):
    controllers = {
        name: dict(points=0, wins=0, draws=0, losses=0, round_difference=0, hp_difference=0)
        for name in sorted({row[side] for row in rows for side in ("p1", "p2")})
    }
    matches = []
    for row, result in zip(rows, results, strict=True):
        p1, p2 = row["p1"], row["p2"]
        forfeits = set(result["forfeits"])
        round_difference = sum((a > b) - (a < b) for _, a, b, _ in result["points"])
        hp_difference = sum(a - b for _, a, b, _ in result["points"])
        awarded = {}
        for name, sign in ((p1, 1), (p2, -1)):
            totals = controllers[name]
            if forfeits:
                outcome = "losses" if name in forfeits else "wins"
            else:
                net = sign * round_difference
                outcome = "wins" if net > 0 else "losses" if net < 0 else "draws"
                totals["round_difference"] += net
                totals["hp_difference"] += sign * hp_difference
            totals[outcome] += 1
            awarded[name] = {"wins": 3, "draws": 1, "losses": 0}[outcome]
            totals["points"] += awarded[name]
        matches.append({**row, "rounds": result["points"], "match_points": awarded,
                        "forfeits": result["forfeits"], "missing_round_callbacks": result["missing_round_callbacks"]})

    def ranking(name):
        totals = controllers[name]
        return (-totals["points"], -totals["round_difference"], -totals["hp_difference"])

    standings, previous = [], None
    for index, name in enumerate(sorted(controllers, key=ranking), 1):
        score = ranking(name)
        if score != previous:
            standings.append({"rank": index, "controllers": []})
        standings[-1]["controllers"].append(name)
        previous = score
    return dict(profile=ARENA_PROFILE, league="arena", track="rushdown", audio=False,
                models=models, controllers=controllers, matches=matches, standings=standings)


def frozen_rows(manifests):
    rows = schedule(list(manifests))
    runtime = load_contract("fightingice").runtime_hash()
    first = next(iter(manifests.values()))
    for name, item in manifests.items():
        if (item["profile"] != ARENA_PROFILE or item["runtime_sha256"] != runtime
                or type(item["seconds"]) is not int or not 1 <= item["seconds"] <= 14400
                or any(item[k] != first[k] for k in ("seconds", "image", "resource_enforced"))
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", item["image"])):
            raise ValueError(f"{name}: incompatible Arena runtime, training budget or resource policy")
    if len({m["trial_id"] for m in manifests.values()}) != len(manifests):
        raise ValueError("duplicate Harbor training trial")
    for row in rows:
        row.update(image=first["image"], seconds=first["seconds"], runtime_sha256=runtime,
                   controllers={row[k]: controller_id(manifests[row[k]]["sha256"]) for k in ("p1", "p2")})
    return rows


def plan(output, assignments):
    schedule([name for name, _ in assignments])
    manifests = {}
    for name, root in assignments:
        sealed = json.loads((root / "submission.json").read_text())
        trial = (root / sealed["trial"]).resolve()
        if (not trial.is_relative_to((root / "harbor/training").resolve()) or trial.name != "result.json"
                or sha(trial) != sealed["trial_sha256"] or sha(root / "isolation.json") != sealed["isolation_sha256"]
                or snapshot(root / "submission") != sealed["sha256"]):
            raise ValueError(f"{name}: the sealed submission does not match its manifest")
        entry = json.loads((trial.parent / "artifacts/data/entry.json").read_bytes())
        result = json.loads(trial.read_text())
        rewards = result["verifier_result"]["rewards"]
        task = root / "prepared" / TASK
        instance = validate(json.loads((task / "tests/instance.json").read_bytes()))
        lock = json.loads(trial.with_name("lock.json").read_bytes())
        if (not grade(entry, instance) or entry["sha256"] != sealed["sha256"]
                or entry["practice_id"] != sealed["practice_id"] or result["id"] != sealed["trial_id"]
                or not lock["task"]["digest"] == sealed["task_digest"] == (task / "DIGEST").read_text().strip()
                or rewards["success"] != 1 or rewards["submission_accepted"] != 1
                or rewards["resource_monitor_missing"] or rewards["resource_enforced"] != sealed["resource_enforced"]
                or instance["seconds"] != sealed["seconds"] or instance["runtime_sha256"] != sealed["runtime_sha256"]):
            raise ValueError(f"{name}: submission differs from collected Harbor evidence")
        practice = root / "practice" / f"{sealed['practice_id']:04d}"
        match = json.loads((practice / "match.json").read_bytes())
        if (match["controllers"]["student"] != controller_id(sealed["sha256"]) or match["image"] != sealed["image"]
                or match["game"] != sealed["practice_id"] or match["league"] != "practice"
                or json.loads((practice / "verified.json").read_bytes()) !=
                json.loads(json.dumps(verify_evidence(practice / "match", match)))):
            raise ValueError(f"{name}: inconsistent native practice evidence")
        manifests[name] = sealed
    rows = frozen_rows(manifests)
    output.mkdir()
    (output / "controllers").mkdir()
    for name, root in assignments:
        if snapshot(root / "submission", output / "controllers" / name) != manifests[name]["sha256"]:
            raise ValueError(f"{name}: submission changed during snapshot")
    dump(output / "schedule.json", rows)
    dump(output / "provenance.json", dict(profile=ARENA_PROFILE, release_sha256=dict(RELEASES),
         image=rows[0]["image"], submissions=manifests))
    return rows


def frozen(output):
    provenance = json.loads((output / "provenance.json").read_text())
    manifests = provenance["submissions"]
    rows = frozen_rows(manifests)
    if (provenance["profile"] != ARENA_PROFILE or provenance["release_sha256"] != dict(RELEASES)
            or provenance["image"] != rows[0]["image"] or json.loads((output / "schedule.json").read_text()) != rows):
        raise ValueError("tournament provenance or schedule disagrees with the frozen roster")
    for name, item in manifests.items():
        if snapshot(output / "controllers" / name) != item["sha256"]:
            raise ValueError(f"{name}: frozen controller files changed")
    return rows, provenance


def checked_match(folder, row):
    recorded = json.loads((folder / "verified.json").read_text())
    native = verify_evidence(folder, row)
    if recorded != json.loads(json.dumps(native)):
        raise ValueError(f"{folder.name}: native evidence disagrees with the verified match")
    return recorded


def summarize(output):
    rows, provenance = frozen(output)
    results = [checked_match(output / f"{index:04d}", row) for index, row in enumerate(rows, 1)]
    return report(rows, results, {k: v["model"] for k, v in provenance["submissions"].items()})


def runtime(tmp, args, image=None):
    engine, moves = tmp / "engine", tmp / "moves"
    install(engine, [args.release, args.resources])
    public_tables(args.resources, moves)
    if image is None:
        image = docker("build", "--quiet", "--provenance=false", "-f", str(HERE / "arena.Dockerfile"), str(HERE),
                       capture_output=True, text=True, timeout=900).stdout.strip()
    return engine, moves, image


def play_tournament(output, args):
    with (output / ".run.lock").open("a") as lock:
        try:
            flock(lock, LOCK_EX | LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("another process is running this tournament") from error
        return _play_tournament(output, args)


def _play_tournament(output, args):
    rows, provenance = frozen(output)
    setups = {name: output / "controllers" / name for name in provenance["submissions"]}
    with TemporaryDirectory(prefix="ftg-tournament-") as tmp:
        engine, moves, image = runtime(Path(tmp), args, provenance["image"])
        def play(assignment):
            index, row = assignment
            folder = output / f"{index:04d}"
            if folder.exists():
                checked_match(folder, row)
                return
            print(f"Match {index}/{len(rows)}: {row['p1']} vs {row['p2']}", flush=True)
            attempt = Path(mkdtemp(prefix=f"attempt-{index:04d}-", dir=output))
            result = run_match(attempt / "match", setups, engine, moves, image, row)
            dump(attempt / "match" / "verified.json", result)
            (attempt / "match").rename(folder)
            attempt.rmdir()

        with ThreadPoolExecutor(max_workers=args.workers) as workers:
            # Only start one batch at a time so an infrastructure failure stops
            # the remaining schedule while preserving completed matches.
            for offset in range(0, len(rows), args.workers):
                list(workers.map(play, enumerate(rows[offset:offset + args.workers], offset + 1)))
    result = summarize(output)
    pending = output / ".leaderboard.json"
    dump(pending, result)
    pending.replace(output / "leaderboard.json")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    author = sub.add_parser("train", help="iterate against three coaches in a native Harbor session")
    author.add_argument("--model", type=Path, required=True)
    author.add_argument("--seconds", type=int, default=1800)
    author.add_argument("--output", type=Path, required=True)
    register = sub.add_parser("plan", help="freeze the schedule and submitted code")
    register.add_argument("--output", type=Path, required=True)
    register.add_argument("entries", nargs="+", metavar="NAME=TRAINING_DIR")
    run = sub.add_parser("run", help="play or resume a frozen tournament")
    sub.add_parser("summarize", help="recompute the leaderboard from native evidence").add_argument("output", type=Path)
    run.add_argument("output", type=Path)
    run.add_argument("--workers", type=int, default=1)
    for command in (author, run):
        command.add_argument("--release", type=Path, required=True)
        command.add_argument("--resources", type=Path, required=True)
    args = parser.parse_args()
    output = outside_checkout(args.output)
    if args.command == "train":
        if not 1 <= args.seconds <= 14400:
            author.error("--seconds must be between 1 and 14400")
        profile = load_native_profile(args.model)
        with TemporaryDirectory(prefix="ftg-training-") as tmp:
            engine, moves, image = runtime(Path(tmp), args)

            def play(destination, setups, match, *, timeout):
                return run_match(destination, setups, engine, moves, image, match, timeout=timeout)

            train(output, args.resources, profile, args.seconds, play, image)
        print(output / "submission.json")
    elif args.command == "plan":
        if any("=" not in entry or not entry.split("=", 1)[1] for entry in args.entries):
            register.error("use NAME=TRAINING_DIR for each sealed controller")
        assignments = [(name, Path(path)) for name, path in (entry.split("=", 1) for entry in args.entries)]
        print(f"Scheduled {len(plan(output, assignments))} matches in {output}")
    elif args.command == "run":
        if args.workers < 1:
            run.error("--workers must be positive")
        print(json.dumps(play_tournament(output, args)["standings"], indent=2))
    else:
        print(json.dumps(summarize(output), indent=2))


if __name__ == "__main__":
    main()
