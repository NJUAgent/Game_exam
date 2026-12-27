#!/usr/bin/env python3
"""Run already frozen Python policies in separate native seats."""
import argparse
import hashlib
import itertools
import json
import math
import time
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game_first_exam/benchmarks/codingame"
sys.path.insert(0, str(GAME))
from match import native_timeout, score, solo_reward

def docker(*args, capture=False):
    return subprocess.run(["docker", *map(str,args)], check=True, text=True,
                          stdout=subprocess.PIPE if capture else subprocess.DEVNULL).stdout

def cpu_limits(cpus, count):
    # A cpuset already bounds the number of CPUs. Stacking a CFS quota can
    # stall the referee or relay until the next quota period.
    return ["--cpuset-cpus", ",".join(cpus)] if cpus else ["--cpus", str(count)]


def save(path, obj):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(obj, indent=2) + "\n")
    temporary.replace(path)

def load_solo_schedule(path, config):
    """Read a sealed, operator-side manifest and verify each exact case."""
    path = path.resolve(strict=True)
    if path.is_relative_to(ROOT):
        raise ValueError("Keep the held-out manifest outside the checkout")
    schedule = json.loads(path.read_text())
    if (set(schedule) != {"schema", "exam", "revision", "cases"}
            or schedule["schema"] != "codingame-solo-cases/1.0"
            or schedule["exam"] != config["id"] or schedule["revision"] != config["revision"]
            or not isinstance(schedule["cases"], list)):
        raise ValueError("Solo manifest does not match the native exam")
    cases = []
    for entry in schedule["cases"]:
        if (not isinstance(entry, dict) or set(entry) != {"path", "sha256", "target"}
                or not isinstance(entry["path"], str) or Path(entry["path"]).is_absolute()
                or type(entry["target"]) is not int or entry["target"] <= 0):
            raise ValueError("Each solo case needs a relative path, digest and positive integer target")
        file = (path.parent / entry["path"]).resolve(strict=True)
        if not file.is_relative_to(path.parent) or file.suffix != ".json":
            raise ValueError("Solo cases must stay beside their manifest")
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError("Solo case does not match its sealed digest")
        cases.append((data, entry["target"]))
    return cases


def score_solo_game(exam, game, target):
    scores = [game["scores"]["0"]]
    timed_out = native_timeout(game)
    if exam in {"bender", "selenia"}:
        metadata = game.get("metadata") or {}
        metadata = json.loads(metadata) if isinstance(metadata, str) else metadata
        key = "Points" if exam == "bender" else "points"
        if not isinstance(metadata, dict) or (scores == [1] and not timed_out and key not in metadata):
            raise ValueError("Missing native optimization score")
        value = float(metadata.get(key, 0))
        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid native optimization score")
        return value, solo_reward(exam, scores, value, target, timeout=timed_out)
    return float(scores == [1]), solo_reward(exam, scores, None, None)


EVIDENCE_SCHEMA = "codingame-arena-evidence/1.0"


def scheduled_matches(roster):
    """Index matches by the operator's case order or seed-major seat permutations."""
    seats = len(roster["entrants"])
    if seats == 1:
        for digest, target in zip(roster["case_sha256"], roster["case_targets"], strict=True):
            yield {"seed": 0, "order": [0], "case_sha256": digest, "target": target}
    else:
        for seed in roster["seeds"]:
            for order in itertools.permutations(range(seats)):
                yield {"seed": seed, "order": list(order)}


def match_receipt(directory, index, scheduled, entrants, raw):
    policies = []
    for seat, entrant in enumerate(scheduled["order"]):
        launched = (directory / f"launched-{seat}").read_text()
        if launched != entrants[entrant]["sha256"]:
            raise ValueError(f"Unexpected policy in {directory}, seat {seat}")
        policies.append(launched)
    return dict(scheduled, index=index, policy_sha256=policies,
                game_sha256=hashlib.sha256(raw).hexdigest())


def native_result(exam, index, scheduled, raw):
    """Derive both the arena row and the reporter's independent recomputation."""
    game = json.loads(raw)
    order = scheduled["order"]
    seats = len(order)
    scores_by_seat = game.get("scores")
    if (game.get("failCause") or not isinstance(game.get("views"), list) or not game["views"]
            or not isinstance(scores_by_seat, dict) or set(scores_by_seat) != set(map(str, range(seats)))
            or any(type(s) is not int for s in scores_by_seat.values())):
        raise ValueError(f"Invalid native game for {exam} match {index}")
    scores = [scores_by_seat[str(i)] for i in range(seats)]
    row = dict(scheduled, scores=scores, timeout=native_timeout(game),
               ranks=[1 + sum(other > scores[order.index(i)] for other in scores) for i in range(seats)],
               winners=[order[i] for i, value in enumerate(scores) if value == max(scores)],
               replay=f"match-{index:03d}/game.json")
    if seats == 1:
        points, credit = score_solo_game(exam, game, scheduled["target"])
        row.update(native_points=points, credit=[credit])
    else:
        seeds = [line.strip() for item in game.get("uinput", []) for line in item.splitlines()
                 if line.strip().startswith("seed=")]
        if seeds != [f"seed={scheduled['seed']}"]:
            raise ValueError(f"Invalid native seed for {exam} match {index}")
        row["credit"] = [score(scores, order.index(i)) for i in range(seats)]
    return row


def series_summary(entrants, rows):
    seats = range(len(entrants))
    games = len(rows)
    return {
        "entrants": entrants,
        "games": games,
        "mean_credit": [sum(r["credit"][i] for r in rows) / games for i in seats],
        "timeout_games": sum(r["timeout"] for r in rows),
        "sole_first_rate": [sum(r["winners"] == [i] for r in rows) / games for i in seats],
        "shared_first_rate": [
            sum(i in r["winners"] and len(r["winners"]) > 1 for r in rows) / games for i in seats
        ],
    }


def practice_provenance(source, exam, revision, *, track, require_cutoff=False):
    """Bind the Harbor 0.31 output snapshot to the independent verdict and sim receipts."""
    from datetime import datetime
    from instance_schema import instance

    source = Path(source)
    if source.is_symlink() or source.parts[-4:] != ("artifacts", "app", "output", "bot.py"):
        raise ValueError("Pass the Harbor output artifact for the tested seat")
    trial = source.resolve(strict=True).parents[3]
    data = trial / "artifacts/data"
    verdict = trial / "verifier"
    native = json.loads((trial / "result.json").read_text())
    final = json.loads((verdict / "final.json").read_text())
    summary = json.loads((data / "summary.json").read_text())
    receipts_raw = (data / "practice-receipts.json").read_bytes()
    receipts = json.loads(receipts_raw)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    expected = instance(track, exam)
    encoded = json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()
    metrics = final["metrics"]
    rewards = (native.get("verifier_result") or {}).get("rewards") or {}
    if (native["trial_name"] != trial.name or native["task_name"].split("/")[-1] != expected["env_id"]
            or native.get("exception_info") or expected["engine_commit"] != revision
            or final["instance_sha256"] != hashlib.sha256(encoded).hexdigest()
            or final["submission_sha256"] != {"bot.py": digest}
            or not final["success"] or not final["result_valid"]
            or any(rewards.get(k) != 1 for k in ("primary_score", "success", "result_valid", "graded_by_submission"))
            or rewards.get("resource_monitor_missing") != 0
            or summary["condition"] != "practice" or summary["exam"] != exam or summary["revision"] != revision
            or metrics["sealed_ns"] != summary["sealed_ns"] or metrics["submission_ready"] != 1
            or metrics["receipts_sha256"] != hashlib.sha256(receipts_raw).hexdigest()
            or not receipts or metrics["steps"] != len(receipts)):
        raise ValueError("Invalid CodinGame authoring evidence")
    for index, receipt in enumerate(receipts):
        replay = (data / f"practice-{index:03d}.json").read_bytes()
        if (hashlib.sha256(replay).hexdigest() != receipt["native_sha256"]
                or receipt["exam"] != exam or receipt["views"] <= 0
                or receipt["finished_ns"] > summary["sealed_ns"]):
            raise ValueError("Mismatched CodinGame practice replay")
    proof = dict(trial=str(trial), completed_practice_matches=len(receipts), source_sha256=digest)
    if require_cutoff:
        limits = json.loads((verdict / "resource_limits.json").read_text())
        if limits.get("record_problems") or not (limits.get("monitor") or {}).get("n_samples"):
            raise ValueError("Missing Harbor resource evidence")
        timing = native["agent_execution"]
        start = datetime.fromisoformat(timing["started_at"]).timestamp()
        elapsed = datetime.fromisoformat(timing["finished_at"]).timestamp() - start
        # The sim hook runs after Harbor's main stop hook. Use its time as an
        # upper bound, never just the time the foreground agent returned.
        stopped = summary["sealed_ns"] / 1e9 - start
        if not 0 <= elapsed <= stopped <= 600:
            raise ValueError("Harbor did not confirm collection within its budget")
        proof["cutoff"] = dict(trial=trial.name, reason="agent_end", elapsed_s=elapsed,
                               stopped_s=stopped, budget_s=600)
    return proof

def fixed_opponent(exam, revision, tier):
    directory = GAME / "opponents" / exam
    manifest = json.loads((directory / "pool.json").read_text())
    if (manifest["revision"] != revision or manifest["exam"] != exam
            or set(manifest["opponents"]) != {"strong", "stronger"}
            or manifest["opponents"]["strong"]["sha256"] == manifest["opponents"]["stronger"]["sha256"]):
        raise ValueError("Fixed opponent pool does not match the native exam revision")
    entry = manifest["opponents"][tier]
    path = directory / "policy.py"
    profile = entry["profile"]
    if (not isinstance(profile, list) or len(profile) != 3 or type(profile[0]) is not int
            or profile[0] < 1 or any(type(value) not in (int, float) or not 0 < value < 10
                                     for value in profile[1:])):
        raise ValueError("Invalid fixed opponent profile")
    # Preserve the calibrated standalone file bytes, including its final blank line.
    source = f"PROFILE = {tuple(profile)!r}\n".encode() + path.read_bytes() + b"\n"
    if hashlib.sha256(source).hexdigest() != entry["sha256"]:
        raise ValueError("Fixed opponent SHA-256 mismatch")
    return path, source, {"version": manifest["version"], "tier": tier, "sha256": entry["sha256"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--environment", type=Path, required=True, help="Generated Harbor task/environment")
    p.add_argument("--policy", action="append", required=True, help="Frozen Python file, in entrant order")
    p.add_argument("--seed", type=int, action="append", default=[])
    p.add_argument("--case", type=Path, action="append", default=[], help="Private BlockOut or Minesweeper case.")
    p.add_argument("--solo-schedule", type=Path, help="Sealed private Selenia or Bender case manifest.")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--track", choices=("one","two","three"), help="One tested policy plus a fixed opponent, or all tested seats")
    p.add_argument("--fixed-tier", choices=("strong", "stronger"),
                   help="Use a frozen NPC in track one. Supply only the tested submission.")
    p.add_argument("--cpu-set", help="Two judge CPUs followed by one per seat, preferably on distinct physical cores")
    p.add_argument("--calibration-only",action="store_true",help="Offline NPC diagnostics only. Not an evaluation of tested agents.")
    p.add_argument("--minimum-games", type=int, help="Override the 20-match formal floor for diagnostics.")
    p.add_argument("--require-cutoff", action="store_true", help="Require native Harbor author cutoff evidence.")
    p.add_argument("--viewer", action="store_true")
    a = p.parse_args()
    cfg=json.loads((a.environment/"judge/engine/exam.json").read_text())
    legacy = cfg.get("backend") == "meanmax-legacy"
    if legacy and a.viewer:
        p.error("Mean Max exports raw referee frames in game.json")
    if any(not -(2**63) <= seed < 2**63 for seed in a.seed):
        p.error("Match seeds must fit a signed 64-bit integer")
    public = json.loads((GAME / "exams.json").read_text()).get(cfg["id"], {})
    if public.get("practice_seed") in a.seed:
        p.error("Choose match seeds distinct from the practice seed")
    n=cfg["seats"]
    solo = n == 1
    cases = []
    if solo:
        if a.seed:
            p.error("Use private case files and one policy for a solo series")
        if cfg["id"] in {"selenia", "bender"} and a.solo_schedule and not a.case:
            cases = load_solo_schedule(a.solo_schedule, cfg)
        elif cfg["id"] in {"blockout", "minesweeper"} and a.case and not a.solo_schedule:
            cases = [(path.read_bytes(), None) for path in a.case]
        else:
            p.error("Use --solo-schedule for Selenia or Bender, or --case for BlockOut or Minesweeper")
        case_inputs = [json.loads(data)["testIn"] for data, _ in cases]
        practice_case = a.environment/"practice/engine/case/test1.json"
        public_input = json.loads(practice_case.read_text())["testIn"]
        if public_input in case_inputs or len(set(case_inputs))!=len(cases):
            p.error("Supply distinct cases disjoint from the public practice input")
        if cfg["id"]=="blockout":
            sequence_seeds=[int(value.split(";",1)[0]) for value in case_inputs]
            if int(public_input.split(";",1)[0]) in sequence_seeds or len(set(sequence_seeds))!=len(sequence_seeds):
                p.error("BlockOut cases require distinct sequences disjoint from practice")
        if cfg["id"]=="minesweeper":
            boards=[int(value) for value in case_inputs]
            if not all(value and -(2**63)<=value<2**63 for value in boards) or len(set(boards))!=len(boards):
                p.error("Minesweeper cases require distinct nonzero signed 64-bit board seeds")
    elif a.case or a.solo_schedule or not a.seed:
        p.error("Multiplayer matches require seeds and no case arguments")
    opponent = None
    opponent_source = None
    if a.fixed_tier:
        if (a.track != "one" or cfg["id"] != "ants" or len(a.policy) != 1
                or a.calibration_only):
            p.error("--fixed-tier requires Ants, --track one and one practiced policy")
        path, opponent_source, opponent = fixed_opponent(cfg["id"], cfg["revision"], a.fixed_tier)
        a.policy.append(str(path))
    if n not in (1,2,3) or len(a.policy)!=n or len(set(a.seed))!=len(a.seed):
        p.error("Exactly one policy per native seat and distinct seeds required")
    minimum_games = a.minimum_games if a.minimum_games is not None else (
        1 if a.calibration_only else 20)
    if a.require_cutoff and (a.calibration_only or minimum_games < 20):
        p.error("Release cutoff evidence requires the full schedule with verified entrants")
    if minimum_games < 1 or (len(cases) if solo else len(a.seed)*math.factorial(n)) < minimum_games:
        p.error("Supply enough distinct seeds to meet the match floor with all seat orders")
    track=a.track or {1:"one",2:"two",3:"three"}[n]
    catalog=json.loads((GAME / "tracks.json").read_text())
    if cfg["id"] not in catalog[track]["games"] or (track!="one" and n!=catalog[track]["tested_seats"]):
        p.error("Game does not belong to this track")
    cpus=a.cpu_set.split(",") if a.cpu_set else []
    if cpus and (len(cpus)!=2+n or len(set(cpus))!=len(cpus) or not all(c.isdecimal() for c in cpus)):
        p.error("Supply two judge CPUs followed by one distinct CPU per seat")
    tested=catalog[track]["tested_seats"]
    proofs = []
    for i,entry in enumerate(a.policy[:tested]):
        path=Path(entry)
        if a.calibration_only:continue
        proofs.append(practice_provenance(
            path, cfg["id"], cfg["revision"], track=track, require_cutoff=a.require_cutoff))
    trials = [proof["trial"] for proof in proofs]
    if len(set(trials)) != len(trials):
        p.error("Tested entrants must come from separate Harbor trials")

    a.output.mkdir(parents=True,exist_ok=False)
    frozen_cases = []
    if solo:
        case_dir = a.output/"cases"
        case_dir.mkdir()
        for index, (data, target) in enumerate(cases):
            case = case_dir/f"case-{index+1:03d}.json"
            case.write_bytes(data)
            frozen_cases.append((case, hashlib.sha256(data).hexdigest(), target))
    entries=[]
    for i,name in enumerate(a.policy):
        data=opponent_source if opponent and i == 1 else Path(name).read_bytes()
        if i < len(proofs) and hashlib.sha256(data).hexdigest() != proofs[i]["source_sha256"]:
            raise ValueError("Policy changed after Harbor verification")
        if len(data)>262144 or not data.strip():
            raise ValueError("Invalid policy size")
        compile(data, "bot.py", "exec")
        frozen=a.output/f"policy-{i}.py"
        frozen.write_bytes(data)
        frozen.chmod(0o444)
        entries.append({"file": frozen.name,"source": str(Path(name).resolve()),"sha256":hashlib.sha256(data).hexdigest()})
    if opponent:
        entries[1]["fixed_pool"] = opponent
    purpose = "calibration_only" if a.calibration_only else (
        "unrated_fixed_opponent" if track == "one" and not solo and not opponent else "practice_then_submit")
    roster = dict(
        purpose=purpose, practice_proofs=proofs, track=track, tested_seats=tested,
        leaderboard_eligible=False, minimum_games=minimum_games, exam=cfg["id"],
        revision=cfg["revision"], seeds=a.seed, entrants=entries,
        case_sha256=[digest for _, digest, _ in frozen_cases],
        case_targets=[target for _, _, target in frozen_cases],
    )
    save(a.output / "roster.json", roster)
    evidence = {"schema": EVIDENCE_SCHEMA,
                "roster_sha256": hashlib.sha256((a.output / "roster.json").read_bytes()).hexdigest(),
                "matches": []}
    judge=docker("build","-q",a.environment/"judge",capture=True).strip().splitlines()[-1]
    seat=docker("build","-q",a.environment/"seat",capture=True).strip().splitlines()[-1]
    save(a.output/"runtime.json",dict(judge_image=judge,seat_image=seat,cpu_set=cpus,seat_memory_mib=128,network="none",track=track,viewer=a.viewer))
    results=[]
    for index, scheduled in enumerate(scheduled_matches(roster)):
        seed, order = scheduled["seed"], scheduled["order"]
        if solo:
            case = frozen_cases[index][0]
            if hashlib.sha256(case.read_bytes()).hexdigest() != scheduled["case_sha256"]:
                raise ValueError("Frozen case changed before launch")
        dest=a.output/f"match-{len(results):03d}"
        dest.mkdir()
        prefix="cg-"+uuid.uuid4().hex[:12]
        containers=[]
        volumes=[]
        try:
            mounts=[]
            commands=[]
            for i,entrant in enumerate(order):
                wire=f"{prefix}-w{i}"
                cid=f"{prefix}-s{i}"
                docker("volume","create",wire)
                volumes.append(wire)
                docker("create","--name",cid,"--network","none","--read-only","--tmpfs","/tmp:size=16m,noexec,nosuid,nodev,mode=1777","--cap-drop","ALL","--cap-add","SETUID","--cap-add","SETGID","--security-opt","no-new-privileges","--pids-limit","24","--memory","128m",*cpu_limits(cpus[i+2:i+3], 1),"-v",wire+":/wire",seat,"python3","-I","/opt/seat.py","worker")
                containers.append(cid)
                docker("cp",a.output/entries[entrant]["file"],cid+":/wire/bot.py")
                docker("start",cid)
                mounts+=["-v",wire+f":/wire/{i}"]
                commands.append(f"python3 -I -u /opt/codingame/seat.py proxy /wire/{i}")
            cid=prefix+"-judge"
            root="/opt/codingame"
            java=[root+"/java/bin/java","-XX:+UseSerialGC","-Xmx384m","--add-opens=java.base/java.lang=ALL-UNNAMED","-Djava.io.tmpdir=/tmp",f"-Dgameexam.exam={cfg['id']}","-Dgameexam.viewer="+str(a.viewer).lower(),"-cp",root+"/classes:"+root+"/deps/*","com.codingame.gameengine.runner.Match","/tmp/game.json",str(cfg["league"]),str(seed),"-",*commands]
            if solo:
                java[-2] = "/tmp/declared-case.json"
                if cfg["id"] == "minesweeper":
                    java.insert(1, "-Dgameexam.minesweeper.seed="+json.loads(case.read_text())["testIn"])
            if legacy:
                java = ["python3", "-I", root+"/legacy_match.py", "/tmp/game.json", str(seed), *commands]
            docker("create","--name",cid,"-w",root,"--network","none",*cpu_limits(cpus[:2], 2),"--memory","1g","--pids-limit","128",*mounts,judge,*java)
            containers.append(cid)
            if solo:
                docker("cp",case,cid+":/tmp/declared-case.json")
            inspect=json.loads(docker("inspect",*containers,capture=True))
            boundary=[]
            for rec in inspect:
                hc=rec["HostConfig"]; mounts={m["Destination"]:m.get("Name") for m in rec["Mounts"] if m["Type"]=="volume"}
                assert hc["NetworkMode"]=="none" and not hc["Privileged"]
                is_seat=rec["Name"].split("-")[-1]!="judge"
                if is_seat: assert set(mounts)=={"/wire"} and hc["ReadonlyRootfs"] and len(hc.get("Binds") or [])<=1 and hc["Memory"]==128*1024**2
                boundary.append(dict(container=rec["Name"],isolated_seat=is_seat,image=rec["Image"],mounts=mounts,network=hc["NetworkMode"],readonly=hc["ReadonlyRootfs"],cpuset=hc["CpusetCpus"],nano_cpus=hc["NanoCpus"],cap_add=hc["CapAdd"],cap_drop=hc["CapDrop"],privileged=hc["Privileged"]))
            assert len({r["mounts"]["/wire"] for r in boundary if r["isolated_seat"]})==n
            save(dest/"runtime-boundary.json",boundary)
            began = time.monotonic()
            docker("start",cid)
            try:
                code=subprocess.check_output(["docker","wait",cid],timeout=180,text=True).strip()
            finally:
                with (dest/"referee.log").open("wb") as log:
                    subprocess.run(["docker","logs",cid],stdout=log,stderr=subprocess.STDOUT)
            referee_wall_s = round(time.monotonic() - began, 3)
            if code!="0":
                raise RuntimeError(f"Native referee exited {code}: {dest}")
            docker("cp",cid+":/tmp/game.json",dest/"game.json")
            if a.viewer:
                docker("cp",cid+":/tmp/codingame",dest/"viewer")
            for i in range(n):
                docker("cp",cid+f":/wire/{i}/launched",dest/f"launched-{i}")
            raw = (dest / "game.json").read_bytes()
            evidence["matches"].append(match_receipt(dest, index, scheduled, entries, raw))
            row = native_result(cfg["id"], index, scheduled, raw)
            row["referee_wall_s"] = referee_wall_s
            results.append(row)
            save(a.output / "results.json", results)
            print(seed, order, row["scores"], row["credit"], flush=True)
        finally:
            for c in reversed(containers):
                subprocess.run(["docker","rm","-f",c],stdout=subprocess.DEVNULL,check=False)
            for v in volumes:
                subprocess.run(["docker","volume","rm",v],stdout=subprocess.DEVNULL,check=False)
    save(a.output / "summary.json", series_summary(entries, results))
    # Only a complete run gets an operator receipt. Never rebuild it from results.json.
    save(a.output / "evidence.json", evidence)


if __name__=="__main__":
    main()
