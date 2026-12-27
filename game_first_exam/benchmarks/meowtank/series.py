#!/usr/bin/env python3
"""Coordinate two independent Harbor development jobs and one private Tank series."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile

import isolated
import schedule

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
TASK = REPO / "game_first_exam/tasks/meowtank/meowtank-bot-i01-standard"
VENDOR = ROOT / "kit/vendor"
SIDES = ("A", "B")
ENGINE = "90d26ce8e710f27e0d7b200172630c8a41722c7b"
MAX_SOURCE = 1 << 20


def dump(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text())


def verify_upstream():
    environment = ROOT / "kit"
    evidence = environment / "UPSTREAM.sha256"
    for line in evidence.read_text().splitlines():
        sha, name = line.split(maxsplit=1)
        if digest((environment / name).read_bytes()) != sha:
            raise ValueError(f"upstream source digest changed: {name}")
    return digest(evidence.read_bytes())


def oracle_completed(job):
    # Harbor can exit zero for a recorded agent failure. An Oracle smoke run
    # must finish its practice script and submit a buildable entry.
    trials = list(job.glob("*/result.json"))
    if len(trials) != 1:
        return False
    record = read(trials[0])
    rewards = (record.get("verifier_result") or {}).get("rewards") or {}
    return (record.get("exception_info") is None and rewards.get("success") == 1
            and rewards.get("graded_by_submission") == 1 and rewards.get("infra_error") == 0)


def develop_slot(run, side, profile, harbor):
    agents = read(profile).get("agents", [])
    if len(agents) != 1 or not isinstance(agents[0], dict):
        raise ValueError(f"{side}: supply a Harbor profile with exactly one agent")
    slot = run / side
    slot.mkdir()
    command = [
        harbor, "run", "--game-suite", "meowtank", "--standard", "--game-network", "restricted",
        "--game-agent-type", "coding", "-c", str(profile.resolve()), "--plugin", "game_harbor:GameRecords",
        "--jobs-dir", str(slot / "jobs"), "--job-name", side, "-y",
    ]
    with (slot / "harbor.log").open("w") as log:
        result = subprocess.run(command, cwd=REPO, env=dict(os.environ, RCB_LIMITS_ENFORCE="1"),
                                stdout=log, stderr=subprocess.STDOUT)
        if (not result.returncode and agents[0].get("name") == "oracle"
                and not oracle_completed(slot / "jobs" / side)):
            print("Oracle did not complete practice and submission.", file=log)
            return side, 1
    return side, result.returncode


def develop(run, args):
    schedule.load(run)
    entrants = tuple(zip(SIDES, (args.a, args.b)))
    if any((run / side).exists() for side in SIDES):
        raise ValueError("development already started for this run; choose a new run")
    if args.parallel:
        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(develop_slot, run, side, profile, args.harbor)
                       for side, profile in entrants]
            results = [f.result() for f in futures]
    else:
        results = [develop_slot(run, side, profile, args.harbor)
                   for side, profile in entrants]
    for side, code in results:
        print(f"{side}: development exit {code}; log {run / side / 'harbor.log'}")
    if any(code != 0 for _, code in results):
        print("Review the trial records before running the official stage.", file=sys.stderr)
        return 1
    return 0


def verified_source(trial, rewards, target):
    """Use the separate verifier verdict and bind its exact input to the official build."""
    final = read(trial / "verifier/final.json")
    instance = read(TASK / "tests/instance.json")
    instance_hash = digest(json.dumps(instance, sort_keys=True, separators=(",", ":")).encode())
    valid = final["success"]
    if (type(valid) is not bool or final["benchmark"] != "meowtank"
            or final["instance_sha256"] != instance_hash or final["result_valid"] is not True
            or final["error_category"] is not None or final["metrics"]["submission_valid"] is not valid
            or final["metrics"]["buildable"] != int(valid)
            or rewards.get("primary_score") != int(valid) or rewards.get("graded_by_submission") != 1
            or rewards.get("infra_error") != 0 or rewards.get("resource_monitor_missing") != 0
            or rewards.get("resource_enforced") != 1):
        raise isolated.InfrastructureError("inconsistent submission verdict or missing monitor evidence")
    if not valid:
        return {"status": "invalid"}
    source = trial / "artifacts/app/output/bot.cpp"
    if (source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1
            or not 1 <= source.stat().st_size <= MAX_SOURCE):
        raise isolated.InfrastructureError("verified source missing or invalid")
    data = source.read_bytes()
    if final["submission_sha256"] != {"bot.cpp": digest(data)}:
        raise isolated.InfrastructureError("verified source hash does not match")
    target.write_bytes(data)
    target.chmod(0o444)
    return {"status": "sealed", "sha256": digest(data), "size": len(data)}


def submission(run, side, target):
    from game_run_status import check_report

    job = run / side / "jobs" / side
    trials = list(job.glob("*/result.json"))
    if check_report([job]) or len(trials) != 1:
        raise isolated.InfrastructureError(f"{side}: expected one complete GameRecords trial")
    trial = trials[0].parent
    provenance = read(job / "game-provenance.json")
    images = job / "runtime-images.json"
    if (provenance["runtime"]["game_network"] != "restricted"
            or provenance["runtime_images"]["sha256"] != digest(images.read_bytes())):
        raise isolated.InfrastructureError(f"{side}: wrong network or runtime evidence")
    inventory = read(images)
    if inventory["complete"] is not True:
        raise isolated.InfrastructureError(f"{side}: incomplete runtime image coverage")
    compilers = {row["image_id"] for row in inventory["containers"]
                 if row["project"] == trial.name.lower() + "__verifier__trial" and row["service"] == "main"}
    if len(compilers) != 1:
        raise isolated.InfrastructureError(f"{side}: missing or ambiguous verifier image")
    record = read(trials[0])
    fault = (record.get("exception_info") or {}).get("exception_type")
    if fault not in (None, "AgentTimeoutError", "NonZeroAgentExitCodeError") or not record.get("agent_execution"):
        raise isolated.InfrastructureError(f"{side}: Harbor development error: {fault}")
    status = verified_source(trial, record["verifier_result"]["rewards"], target)
    status.update(trial=str(trials[0].relative_to(run)), agent_exception=fault, verifier=compilers.pop())
    return status


@contextmanager
def game_deadline():
    def alarm(*_):
        raise isolated.InfrastructureError("referee exceeded the series wall time safeguard")

    previous = signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, 720)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def _native_modules():
    sys.path.insert(0, str(VENDOR))
    try:
        import core
        import engine
        return core, engine
    finally:
        sys.path.pop(0)


def play(run, maps, binaries, runtime, cpus):
    core, engine = _native_modules()
    kit = run / "judge"
    shutil.copytree(VENDOR, kit)
    core.set_kit(kit)
    output = run / "games"
    output.mkdir()
    rows, errors = [], []
    try:
        info = engine.info()
        if (info["budget_kind"], info["first_ms"], info["turn_ms"],
                info["wall_first_ms"], info["wall_turn_ms"]) != ("cpu", 2000, 50, 4000, 2000):
            raise isolated.InfrastructureError(f"unexpected native clock configuration: {info}")
        for game in schedule.games(maps):
            seat = game["a_seat"]
            names = list(SIDES if seat == 0 else reversed(SIDES))
            commands = [binaries[name] for name in names]
            for attempt in (1, 2):
                try:
                    with game_deadline(), isolated.native_transport(core, runtime):
                        result, replay = core.run_match(
                            engine.Game, commands, names, game["seed"],
                            style=schedule.STYLES.index(game["style"]),
                            affinity=cpus, record=True,
                        )
                except (core.MatchError, isolated.InfrastructureError, OSError) as exc:
                    error = {"id": game["id"], "attempt": attempt, "reason": str(exc)}
                    errors.append(error)
                    dump(run / "attempt-errors.json", errors)
                    if attempt == 2:
                        return rows, errors, info
                    engine.shutdown()
                    continue
                dump(output / f"{game['id']}.json", replay)
                rows.append({**game, "points_a": result["score"][seat],
                             "points_b": result["score"][1 - seat], "turns": result["turns"],
                             "reason": result["reason"], "signature": result["sig"],
                             "faults": result["n_faults"], "attempt": attempt})
                print(f"{len(rows)}/30 games completed", flush=True)
                break
    finally:
        engine.shutdown()
    return rows, errors, info


def _check_fields(record, expected, game_id, *, csv_row=False):
    """Accept native values or their exact CSV representation, never bool as a score."""
    for key, wanted in expected.items():
        actual = record.get(key)
        if csv_row and isinstance(actual, str) and actual == str(wanted):
            continue
        if type(wanted) is float and type(actual) is int and actual == wanted:
            continue
        if type(actual) is not type(wanted) or actual != wanted:
            raise ValueError(f"{game_id}: inconsistent {key}")


@contextmanager
def _grading_referee():
    """Build from the pinned SDK, never from executables in an archived run."""
    verify_upstream()
    core, engine = _native_modules()
    with tempfile.TemporaryDirectory() as tmp:
        previous = core.KIT
        core.set_kit(shutil.copytree(VENDOR, Path(tmp) / "judge", ignore=shutil.ignore_patterns("build")))
        try:
            yield engine
        finally:
            engine.shutdown()
            core.set_kit(previous)


def _replay_score(engine, game, replay):
    """Rebuild the starting board from the commitment, then resolve the orders without bots."""
    game_id, seat = game["id"], game["a_seat"]
    names = list(SIDES if seat == 0 else reversed(SIDES))
    style = schedule.STYLES.index(game["style"])
    result = replay["result"]
    identity = {"seed": game["seed"], "names": names}
    _check_fields(replay, {**identity, "style": style, "mode": "formal"}, game_id)
    _check_fields(result, identity, game_id)
    with closing(engine.Game(2, game["seed"], style=style)) as judge:
        _check_fields(replay, {"engine": judge.header()["engine"], "start": judge.start}, game_id)
        for pair in replay["orders"]:
            if (judge.done or not isinstance(pair, list) or len(pair) != 2
                    or any(not isinstance(order, str) or not order.isprintable() for order in pair)):
                raise ValueError(f"{game_id}: invalid replay orders")
            if judge.step(pair)["orders"] != pair:
                raise ValueError(f"{game_id}: noncanonical replay orders")

        # A native forfeit stops *before* the faulting turn. Its board is still live.
        # Use the referee's process reports, not the claimed winner or forfeited list.
        bots = result["bots"]
        if len(bots) != 2:
            raise ValueError(f"{game_id}: expected two bot reports")
        dead = [i for i, bot in enumerate(bots) if bot["dead"]]
        if dead:
            faults = {(f["turn"], f["seat"]) for f in replay["faults"]}
            if judge.done or any((judge.turn + 1, i) not in faults for i in dead):
                raise ValueError(f"{game_id}: inconsistent forfeit")
            judge.forfeit(dead)
        if not judge.done:
            raise ValueError(f"{game_id}: unfinished replay")
        native = judge.result()
        signature = judge.signature()
    _check_fields(result, {**native, "sig": signature, "n_faults": len(replay["faults"])}, game_id)
    if any(type(p) not in (float, int) for p in result["score"]):
        raise ValueError(f"{game_id}: invalid native score")
    return {"points_a": native["score"][seat], "points_b": native["score"][1 - seat],
            "turns": native["turns"], "reason": native["reason"], "signature": signature,
            "faults": len(replay["faults"])}


def summary(rows, run=None):
    """Grade play() rows or csv.DictReader rows against a trusted run directory.

    Only verified results count. A partial series has no winner, and conflicting
    records raise ValueError before official() publishes the CSV or match report.
    """
    if run is None:
        raise ValueError("grading requires the committed run and native replays")
    maps = schedule.load(run)
    match = run / "official"
    if read(match / "provenance.json")["schedule_sha256"] != schedule.commitment(maps):
        raise ValueError("official match does not match the schedule commitment")
    remaining = {game["id"]: game for game in schedule.games(maps)}
    pairs = []
    for row in rows:
        game_id = row.get("id")
        game = remaining.pop(game_id, None)
        if game is None:
            raise ValueError(f"unknown or duplicate game: {game_id}")
        _check_fields(row, game, game_id, csv_row=True)
        pairs.append((game, row))

    verified = []
    with _grading_referee() as engine:
        for game, row in pairs:
            game_id = game["id"]
            replay = read(match / "games" / f"{game_id}.json")
            points = _replay_score(engine, game, replay)
            if set(row) != game.keys() | points.keys() | {"attempt"}:
                raise ValueError(f"{game_id}: unexpected game fields")
            _check_fields(row, points, game_id, csv_row=True)
            verified.append(points)

    totals = {}
    for side in SIDES:
        points = [row[f"points_{side.lower()}"] for row in verified]
        totals[side] = {"wins": points.count(1), "draws": points.count(0.5),
                        "losses": points.count(0), "points": sum(points)}
    a, b = (totals[side]["points"] for side in SIDES)
    winner = None if remaining else ("A" if a > b else "B" if b > a else "draw")
    return {"games_played": len(verified), "status": "incomplete" if remaining else "complete",
            "winner": winner, "scores": totals}


def official(run, args):
    maps = schedule.load(run)
    if isolated.docker("info", "--format", "{{.CgroupVersion}}") != "2":
        raise isolated.InfrastructureError("official play requires local cgroup v2")
    match = run / "official"
    match.mkdir()
    submissions = {side: submission(run, side, match / f"{side}.cpp") for side in SIDES}
    if submissions["A"]["verifier"] != submissions["B"]["verifier"]:
        raise isolated.InfrastructureError("different verifier toolchains for the two submissions")
    compiler = {"verifier": isolated.image_id(submissions["A"]["verifier"]),
                "runtime": isolated.image_id(isolated.RUNTIME)}
    compiler_version = isolated.docker(
        "run", "--rm", *isolated.SANDBOX, "--entrypoint", "/usr/bin/g++",
        compiler["verifier"], "-dumpfullversion",
    )
    match_record = {"engine_commit": ENGINE, "schedule_sha256": schedule.commitment(maps),
                    "images": compiler, "kernel": platform.release(), "architecture": platform.machine(),
                    "compile_flags": isolated.FLAGS, "compiler": compiler_version,
                    "upstream_manifest_sha256": verify_upstream(), "submissions": submissions}
    binaries = {}
    for side in SIDES:
        if submissions[side]["status"] != "sealed":
            continue
        try:
            binary = isolated.compile_bot(compiler["verifier"], match / f"{side}.cpp", match / side, VENDOR)
        except isolated.CompileFailure as exc:
            submissions[side].update(status="compile_failure", reason=str(exc))
            continue
        submissions[side]["binary_sha256"] = digest(binary.read_bytes())
        binaries[side] = binary
    if len(binaries) < 2:
        winner = next(iter(binaries), None)
        dump(match / "match.json", {**match_record, "status": "forfeit" if winner else "no_valid_submissions",
                                     "winner": winner, "games_played": 0})
        return 0 if winner else 1
    cpus = [[cpu] for cpu in args.cpus] if args.cpus else None
    dump(match / "provenance.json", {**match_record, "cpus_by_seat": cpus})
    rows, errors, native = play(match, maps, binaries, compiler["runtime"], cpus)
    grading = summary(rows, run)
    if rows:
        with (match / "games.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    dump(match / "revealed-schedule.json", maps)
    report = {**match_record, **grading, "native": native, "infrastructure_errors": errors}
    dump(match / "match.json", report)
    print(json.dumps({key: report[key] for key in ("status", "winner", "games_played", "scores")}, indent=2))
    return int(report["status"] != "complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    for stage in ("prepare", "develop", "official"):
        command = stages.add_parser(stage)
        command.add_argument("run", type=Path)
        if stage == "develop":
            command.add_argument("--a", type=Path, required=True)
            command.add_argument("--b", type=Path, required=True)
            command.add_argument("--harbor", default="harbor")
            command.add_argument("--parallel", action="store_true")
        if stage == "official":
            command.add_argument("--cpus", nargs=2, type=int, metavar=("SEAT0", "SEAT1"))
    args = parser.parse_args()
    run = args.run.resolve()
    if run.is_relative_to(ROOT.parents[2]):
        parser.error("keep private schedules and run artifacts outside the repository")
    if args.stage == "prepare":
        print(schedule.prepare(run))
    elif args.stage == "develop":
        verify_upstream()
        return develop(run, args)
    else:
        if args.cpus and (args.cpus[0] == args.cpus[1] or any(cpu < 0 for cpu in args.cpus)):
            parser.error("choose two distinct host CPUs")
        return official(run, args)


if __name__ == "__main__":
    sys.exit(main())
