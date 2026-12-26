#!/usr/bin/env python3
"""Coordinate one Soccer Arena event without mixing the two development jobs."""
import argparse
import gzip
import json
import math
import os
import statistics
import subprocess
import sys
import uuid
from hashlib import sha256
from pathlib import Path

from harbor.models.trial.config import AgentConfig

from game_agent_config import effective_agent_id
from game_instructions import target
from prepare_games import load_suite, prepare
from soccer_harbor import harbor_env, trial_record

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "game_first_exam/benchmarks/soccer-arena"
sys.path.insert(0, str(ENGINE))
from metric_rules import TICKS_PER_SECOND, validate_leg
from soccer_live import run_live_leg

TASK_PREFIX = "soccer-arena-"
DEFAULT_NODE = "node"
BASELINE = ENGINE / "kit/fixed_opponent.js"
STARTER = ENGINE / "native/shared/brains/baseline.js"


def sha(data):
    return sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, obj):
    pending = path.with_name(path.name + ".tmp")
    pending.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    pending.replace(path)


def develop(slot, profile, directory, config, task, harbor):
    name = "soccer-dev-" + uuid.uuid4().hex
    command = [harbor, "run", "-c", str(config), "-c", str(profile),
               "--plugin", "soccer_harbor:SoccerRecords", "--jobs-dir", str(directory / "jobs"),
               "--job-name", name, "-y"]
    job = directory / "jobs" / name
    try:
        subprocess.run(command, cwd=ROOT, env=harbor_env(), check=True, timeout=3600)
        record = trial_record(job, task.name, (task / "DIGEST").read_text().strip())
        if record["status"] == "sealed":
            source = Path(record["evidence"]).with_name("brain.js")
            (directory / (slot + ".js")).write_bytes(source.read_bytes())
        return dict(record, slot=slot)
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        return {"status": "infrastructure_error", "job": str(job), "error": str(exc)}


def docker_image(env=None):
    worker_sources = [ENGINE / "worker.Dockerfile", ENGINE / "brain_process.js",
                      ENGINE / "package.json", *sorted((ENGINE / "native/shared").rglob("*.js")),
                      *[ENGINE / "native/server/arena" / name
                        for name in ("brainbox.js", "sandbox.js", "validate_worker.js")]]
    digest = sha(b"".join(p.read_bytes() for p in worker_sources))
    image = "gameexam-soccer-worker:" + digest
    inspect = ["docker", "image", "inspect", "--format", "{{.Id}}", image]
    local = subprocess.run(inspect, capture_output=True, text=True, env=env, check=False)
    if local.returncode == 0:
        return local.stdout.strip()
    subprocess.run(["docker", "build", "--pull=false", "--provenance=false", "-f", str(ENGINE / "worker.Dockerfile"),
                    "-t", image, str(ENGINE)], env=env, check=True)
    return subprocess.check_output(inspect, text=True, env=env).strip()


def replay_terminal(stream, leg):
    """Check the native recording without reconstructing private player state."""
    swaps = [[], []]
    last_sample = None
    top = {}
    millis = clock = 0
    result = None
    for line in stream:
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("invalid replay record")
        if result is not None:
            if row.get("k") != "end" or row.get("result") != result or next(stream, None) is not None:
                raise ValueError("replay footer differs from the terminal event")
            if (last_sample is None or last_sample["score"] != leg["score"] or last_sample["shots"] != leg["shots"]
                    or len(last_sample["xg"]) != 2
                    or any(not math.isclose(x, y, rel_tol=0, abs_tol=0.005000001)
                           for x, y in zip(last_sample["xg"], leg["xg"]))):
                raise ValueError("replay final statistics mismatch")
            if leg["mode"] == "live":
                for seat, history in enumerate(leg["version_history"]):
                    expected = [(v["version"], v["source"], v["source_sha256"], v["live_at"])
                                for v in history[1:]]
                    if swaps[seat] != expected:
                        raise ValueError("replay live version mismatch")
            elif any(swaps):
                raise ValueError("unexpected swap during sealed match")
            return millis, clock, top, result
        if row.get("k") == "f":
            # Keyframes are absolute. Subsequent frames store integer deltas
            # (milliseconds and hundredths of a match minute) and changed fields.
            if row.get("K"):
                millis = clock = 0
                top = {}
            elif not top:
                raise ValueError("replay missing initial keyframe")
            if (type(row.get("t")) is not int or type(row.get("c")) is not int
                    or not isinstance(row.get("g", {}), dict)):
                raise ValueError("invalid replay frame")
            millis += row["t"]
            clock += row["c"]
            top.update(row.get("g", {}))
        elif row.get("k") == "a":
            event = row.get("event")
            if not isinstance(event, dict):
                raise ValueError("invalid replay event")
            if event.get("type") == "timeline":
                last_sample = event["sample"]
            if event.get("type") == "swap":
                seat, version = event["team"], event["version"]
                if seat not in (0, 1) or version["team"] != seat:
                    raise ValueError("invalid swap seat")
                swaps[seat].append((version["n"], version["source"], sha(version["code"].encode()),
                                    version["liveAt"]))
            if event.get("type") != "end":
                continue
            result = event.get("result")
            if not isinstance(result, dict):
                raise ValueError("missing replay end result")
        elif row.get("k") == "end":
            raise ValueError("missing replay end event")
    raise ValueError("missing replay end record")


def verify_replay(path, leg, *, require_orders=False):
    # The v1.2 archive predates private order files. New events always require both.
    if require_orders or "orders_sha256" in leg:
        orders = [sha(path.with_name(f"orders-{seat}.csv.gz").read_bytes()) for seat in (0, 1)]
        if leg.get("orders_sha256") != orders:
            raise ValueError("validated orders digest differs")
    if sha(path.read_bytes()) != leg["replay_sha256"]:
        raise ValueError("replay digest differs")
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        header = json.loads(next(stream, "{}"))
        if (not isinstance(header, dict) or header.get("format") != "football-recording/1"
                or header.get("kind") != "arena" or header.get("halfLengthSec") != leg["half_length_s"]
                or header.get("snapshotHz") != TICKS_PER_SECOND // 2
                or header.get("seed") != leg["seed"] or header.get("repeat") != leg.get("repeat")
                or (leg.get("repeat") is not None and header.get("side") != leg["side"])
                or header.get("source_sha256") != leg["source_sha256"]):
            raise ValueError("replay header mismatch")
        millis, clock, frame, result = replay_terminal(stream, leg)

    # _end emits a final snapshot even on odd ticks or when the last tick was
    # already recorded. Frame count alone therefore cannot identify the last tick.
    home, away = leg["score"]
    winner = 0 if home > away else 1 if away > home else -1
    if (millis != round(leg["ticks"] * 1000 / TICKS_PER_SECOND)
            or millis != round(leg["sim_seconds"] * 1000)
            or frame.get("score") != leg["score"] or result.get("score") != leg["score"]
            or result.get("reason") != leg["reason"] or result.get("winner") != winner):
        raise ValueError("replay end mismatch")
    if leg["reason"] == "fulltime":
        if frame.get("phase") != "fulltime" or frame.get("half") != 2 or clock != 9000 or result.get("clock") != 90:
            raise ValueError("replay does not reach full time")
    elif (not frame.get("phase") or frame["phase"] == "fulltime" or not 0 <= clock <= 9000
          or type(result.get("clock")) not in (int, float)
          or not math.isclose(result["clock"], clock / 100, rel_tol=0, abs_tol=0.050001)):
        # The event rounds to tenths of a minute, the frame to hundredths.
        raise ValueError("inconsistent replay clock at policy failure")


def check_entry(node, src, image, name, output, env=None):
    probe = subprocess.run(
        [node, str(ENGINE / "entry_check.js"), str(src), image, name],
        capture_output=True, text=True, env=env, check=False, timeout=150)
    if probe.returncode:
        raise RuntimeError("formal worker preflight failed to execute")
    record = json.loads(probe.stdout)
    write_json(output, record)
    if record.get("infrastructure_error") or record.get("error") == "worker response timed out":
        raise RuntimeError("formal worker unavailable")
    return record.get("ok") is True


def play_leg(node, directory, seed, side, repeat, hashes, image, env=None):
    for attempt in (1, 2):
        prefix = "soccer-" + uuid.uuid4().hex
        suffix = "" if attempt == 1 else "-retry"
        out = directory / f"leg-{seed}-{side}-{repeat}{suffix}"
        logfile = out.with_suffix(".log")
        try:
            with logfile.open("x") as log:
                subprocess.run([node, str(ENGINE / "play.js"), "--brain", str(directory / "A.js"),
                                "--opponent", str(directory / "B.js"), "--seed", str(seed), "--side", side,
                                "--mode", "official", "--repeat", str(repeat), "--out", str(out), "--worker-image", image,
                                "--worker-prefix", prefix], stdout=log, stderr=subprocess.STDOUT,
                               env=env, check=True, timeout=1120)
            leg = read_json(out / "result.json")
            validate_leg(leg, seed, side, hashes, repeat=repeat)
            verify_replay(out / "replay.arena.gz", leg, require_orders=True)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            write_json(out.with_suffix(".failure.json"), {"error": str(exc), "log": str(logfile)})
            if attempt == 2:
                return {"status": "infrastructure_error", "seed": seed, "side": side, "repeat": repeat, "log": str(logfile)}
        else:
            seat = int(side == "away")
            return {"status": leg["reason"], "result": str(out / "result.json"),
                    "seed": seed, "side": side, "repeat": repeat, "attempt": attempt,
                    "a_xgd": leg["xgd"] if leg["reason"] == "fulltime" else None,
                    "score_home_away": leg["score"], "goals_a": leg["score"][seat],
                    "goals_b": leg["score"][1 - seat], "policy_failures": leg["policy_failures"]}
        finally:
            try:
                subprocess.run(["docker", "rm", "-f", prefix + "-0", prefix + "-1"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               env=env, check=False, timeout=15)
            except (OSError, subprocess.TimeoutExpired) as exc:
                write_json(out.with_suffix(".cleanup.json"), {"error": str(exc)})


def play_series(node, directory, seeds, repeats_per_side, image, env=None, *, live_leg=None, single_side=None):
    rows = []
    if live_leg is None:
        hashes = [sha((directory / (slot + ".js")).read_bytes()) for slot in "AB"]
        seats = {"home": hashes, "away": hashes[::-1]}
    else:
        seats = dict.fromkeys(("home", "away"))
    if single_side:
        seats = {single_side: seats[single_side]}
    for seed in seeds:
        for repeat in range(1, repeats_per_side + 1):
            for side, expected in seats.items():
                leg = (play_leg(node, directory, seed, side, repeat, expected, image, env)
                       if live_leg is None else live_leg(seed, side, repeat))
                rows.append(leg)
                write_json(directory / "legs.json", rows)
    return rows


def finish_series(summary, rows):
    """Compute the table directly from checked legs. A partial schedule has no winner."""
    official = summary["scope"] == "official"
    seeds = list(range(7003, 7010)) if official else summary["official_seeds"]
    repeats = 2 if official else summary["repeats_per_side"]
    sides = ("home", "away") if official or not summary["single_side"] else (summary["single_side"],)
    expected = {(side, repeat) for side in sides for repeat in range(1, repeats + 1)}
    finished = [row for row in rows if row["status"] == "fulltime"]
    completed_seeds = []
    for seed in seeds:
        legs = [leg for leg in finished if leg["seed"] == seed]
        if len(legs) == len(expected) and {(r["side"], r["repeat"]) for r in legs} == expected:
            completed_seeds.append({"seed": seed, "a_xgd": statistics.mean(leg["a_xgd"] for leg in legs)})
    complete = len(completed_seeds) == len(seeds) and len(rows) == len(seeds) * len(expected)
    goal_outcomes = {
        "wins": sum(row["goals_a"] > row["goals_b"] for row in finished),
        "draws": sum(row["goals_a"] == row["goals_b"] for row in finished),
        "losses": sum(row["goals_a"] < row["goals_b"] for row in finished),
    }
    for key in ("a_xgd", "b_xgd", "winner"):
        summary.pop(key, None)
    summary.update(legs=rows, completed_seeds=completed_seeds, a_goal_outcomes=goal_outcomes,
                   status="complete" if complete else "incomplete", rankable=complete and official)
    if complete:
        xgd = statistics.mean(row["a_xgd"] for row in completed_seeds)
        summary.update(a_xgd=xgd, b_xgd=-xgd,
                       winner="A" if xgd > 0 else "B" if xgd < 0 else "draw")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("vs-baseline", "agent-duel"))
    parser.add_argument("--profile-a", type=Path, required=True)
    parser.add_argument("--profile-b", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node", default=DEFAULT_NODE)
    parser.add_argument("--harbor", default="harbor")
    smoke = parser.add_mutually_exclusive_group()
    smoke.add_argument("--smoke-leg", choices=("home", "away"), help="one full-length unranked control match")
    smoke.add_argument("--smoke", action="store_true", help="run just the first full-length mirrored pair")
    parser.add_argument("--referee-docker-host", help="Docker socket dedicated to formal policy workers")
    args = parser.parse_args()
    args.smoke = args.smoke or bool(args.smoke_leg)
    if bool(args.profile_b) != (args.task == "agent-duel"):
        parser.error("the duel requires profiles A and B; the fixed opponent uses only A")
    profiles = [p.resolve(strict=True) for p in (args.profile_a, args.profile_b) if p]
    for profile in profiles:
        conf = read_json(profile)
        if (conf.get("schema_version") != 2
                or set(conf) - {"schema_version", "agents", "n_samples", "n_concurrent_trials", "retry"}
                or len(conf.get("agents", [])) != 1 or conf.get("n_samples", 1) != 1
                or conf.get("n_concurrent_trials", 1) != 1 or conf.get("retry", {}).get("max_retries", 0)):
            parser.error("use a single-agent, no-retry Harbor profile")
        agent = AgentConfig.model_validate(conf["agents"][0])
        identity = effective_agent_id(agent)
        if identity not in ("oracle", "nop") and target(identity, kwargs=agent.kwargs).agent_type != "coding":
            parser.error("Soccer Arena accepts coding agents or oracle/nop controls")
    node_version = subprocess.check_output([args.node, "--version"], text=True).strip()
    if node_version != "v22.23.4":
        parser.error("official simulation requires Node 22.23.4")
    directory = args.output.resolve()
    directory.mkdir(parents=True, mode=0o700)
    suite, plans = load_suite("soccer-arena")
    live = args.task == "vs-baseline"
    task_name = TASK_PREFIX + args.task + ("-i01-realtime" if live else "-i01-standard")
    task, _, instance = plans[task_name]
    config = prepare(suite, plans, [row for row in suite["tasks"] if row["name"] == task_name],
                     directory / "prepared.json", network="restricted")
    referee_env = os.environ.copy()
    if args.referee_docker_host:
        referee_env.pop("DOCKER_CONTEXT", None)
        referee_env["DOCKER_HOST"] = args.referee_docker_host
    for token in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY", "OPENROUTER_API_KEY"):
        referee_env.pop(token, None)
    image = docker_image(referee_env)
    seeds = instance["official_seeds"][:1] if args.smoke else instance["official_seeds"]
    repeats = 1 if args.smoke else instance["official_repeats_per_side"]
    summary = {"schema": "soccer-arena-event/1.1", "task": task_name,
               "rankable": False, "instance_sha256": sha((task / "tests/instance.json").read_bytes()),
               "task_digest": (task / "DIGEST").read_text().strip(), "node_version": node_version,
               "upstream": read_json(ENGINE / "SOURCE.json")["commit"], "worker_image": image,
               "official_seeds": seeds, "repeats_per_side": repeats,
               "scheduled_matches": len(seeds) * repeats * (1 if args.smoke_leg else 2),
               "single_side": args.smoke_leg,
               "scope": "smoke" if args.smoke else "official",
               "mode": "live" if live else "sealed",
               "fixed_policy_sha256": instance["practice_opponent_sha256"], "development": {}}
    if live:
        starter = STARTER.read_bytes()
        opponent = BASELINE.read_bytes()
        if sha(opponent) != instance["practice_opponent_sha256"]:
            raise ValueError("fixed opponent differs from the frozen policy")
        (directory / "A.js").write_bytes(starter)
        (directory / "B.js").write_bytes(opponent)
        summary["starting_policy_sha256"] = sha(starter)
        summary["status"] = "playing"
        write_json(directory / "event.json", summary)

        def live_leg(seed, side, repeat):
            return run_live_leg(args.node, args.harbor, profiles[0], directory, config, ENGINE,
                                seed, side, repeat, directory / "A.js", directory / "B.js", image,
                                referee_env, verify_replay, summary["task_digest"])

        rows = play_series(args.node, directory, seeds, repeats, image,
                           live_leg=live_leg, single_side=args.smoke_leg)
        finish_series(summary, rows)
        write_json(directory / "event.json", summary)
        print(json.dumps({"status": summary["status"], "event": str(directory / "event.json")}))
        return int(summary["status"] != "complete")
    write_json(directory / "event.json", summary)
    for slot, profile in zip("AB", profiles):
        record = develop(slot, profile, directory, config, task, args.harbor)
        if record.get("instance_sha256") != summary["instance_sha256"]:
            record["status"] = "infrastructure_error"
        summary["development"][slot] = record
        write_json(directory / "event.json", summary)
    for slot, record in summary["development"].items():
        if record["status"] == "sealed":
            try:
                if not check_entry(args.node, directory / (slot + ".js"), image,
                                   "soccer-load-" + uuid.uuid4().hex, directory / (slot + "-load.json"), referee_env):
                    record["status"] = "no_entry"
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                record.update(status="infrastructure_error", reason=str(exc))
    statuses = {slot: r["status"] for slot, r in summary["development"].items()}
    if "infrastructure_error" in statuses.values():
        summary["status"] = "infrastructure_error"
    elif set(statuses.values()) != {"sealed"}:
        summary["status"] = "no_entry"
        if args.task == "agent-duel" and list(statuses.values()).count("sealed") == 1:
            summary["forfeit_winner"] = next(slot for slot, status in statuses.items() if status == "sealed")
    else:
        rows = play_series(args.node, directory, seeds, repeats, image, referee_env,
                           single_side=args.smoke_leg)
        finish_series(summary, rows)
    write_json(directory / "event.json", summary)
    print(json.dumps({"status": summary["status"], "event": str(directory / "event.json")}))
    return int(summary["status"] in {"infrastructure_error", "incomplete"})


if __name__ == "__main__":
    raise SystemExit(main())
