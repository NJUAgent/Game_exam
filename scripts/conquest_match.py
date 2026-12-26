"""Pair two independent Conquest trials and validate the replay-backed scores."""
import gzip
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "game_first_exam/tasks/conquest"
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/conquest"))
from instance_schema import PROGRAM, EVENTS
from metric_rules import schedule, score, validate_clock


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_collection(trial):
    """Harbor 0.31.0 logs hook failures and can still download artifacts and grade."""
    log = trial / "trial.log"
    require(log.is_file(), "missing Harbor collection log")
    events = [line for line in log.read_text(errors="replace").splitlines()
              if line.startswith(("Collect hook in service '", "Failed to stop main service"))
              or line == "Main service stopped"]
    require(events == ["Collect hook in service 'main' completed", "Main service stopped",
                       "Collect hook in service 'rcb_monitor' completed", "Collect hook in service 'sim' completed"],
            "incomplete Harbor collection or main shutdown")


def validated_run(trial, task_dir):
    """Bind the collected file to Harbor's job, sealed trial, instruction and Docker evidence."""
    from game_evidence import delivery_record, network_record, read_job, read_result
    from game_instructions import target
    from game_network import stage as prepare
    from game_reports import grading_issue, output_collected
    from game_run_status import check_report
    from task_conventions import task_toml

    job = trial.parent
    require(check_report([job]) == 0, "incomplete Harbor report")
    config, lock, plans = read_job(job)
    require(lock.harbor.version == "0.31.0" and trial.name in plans, "wrong Harbor version or trial")
    validate_collection(trial)
    plan = plans[trial.name]
    path = trial / "result.json"
    result, issue = read_result(path, read(path), plan)
    require(not issue and output_collected(trial), "invalid Harbor result or output transfer")
    provenance = read(job / "game-provenance.json")
    runtime = provenance["runtime"]
    observed = runtime["network_policies"][trial.name]
    network = network_record(plan, observed, inference_host=runtime.get("harbor_inference_host"),
                             require_isolation=True)
    require(network and not network["unknown_model_hosts"] and runtime["game_network"] == "restricted",
            "missing restricted Docker evidence")
    image = network["isolation"]["verifier"]["services"]["main"]["image_id"]
    prompt = delivery_record(plan.task.path, task_toml(plan.task.path), config)
    require(provenance["instructions"][task_dir.name] == prompt and not prompt["extra_instructions"]
            and prompt["agent_type"] == "coding" and prompt["selected_by"] == "agent_type",
            "expected the coding instruction")
    # A staged digest contains the resolved Agent identity. Recreate each copy separately.
    who = target(prompt["agent_id"], "coding" if prompt["explicit_type"] else None,
                 kwargs=plan.agent.kwargs)
    with tempfile.TemporaryDirectory() as tmp:
        frozen = prepare(task_dir, Path(tmp), "restricted", instruction_target=who)
        require(plan.task.digest == (frozen / "DIGEST").read_text().strip(), "different staged task")
    verifier = trial / "verifier"
    rewards = result.verifier_result.rewards
    require(not grading_issue(rewards, read(verifier / "metrics.json"), read(verifier / "final.json"),
                              "submission_present", read(verifier / "reward.json"), "standard")
            and rewards.get("resource_monitor_missing") == 0, "inconsistent verifier records")
    timing = result.agent_execution
    require(timing and timing.started_at and timing.finished_at, "missing Harbor clock")
    clock = dict(trial=result.trial_name, started=timing.started_at.timestamp(),
                 ended=timing.finished_at.timestamp(),
                 exception=result.exception_info.exception_type if result.exception_info else None)
    return clock, image


def stage(trials, entries, task_dir):
    require(set(trials) == {"A", "B"}, "exactly two agents A and B required")
    entries.mkdir()
    audit = {}
    source_digest = (task_dir / "DIGEST").read_text().strip()
    instance = read(task_dir / "tests/instance.json")
    for name, trial in trials.items():
        lock = read(trial / "lock.json")
        task = lock["task"]
        agent = lock["agent"]
        result = read(trial / "result.json")
        verifier = trial / "verifier"
        event = read(verifier / "event.json")
        metrics = read(verifier / "metrics.json")
        require(task["name"] == task_dir.name
                and lock["timeout_multiplier"] == 1 and lock.get("agent_timeout_multiplier", 1) in (None, 1)
                and not agent.get("override_timeout_sec")
                and not agent.get("max_timeout_sec"), "different task or budget")
        clock, image = validated_run(trial, task_dir)
        require(event["protocol"] == PROGRAM
                and event["instance_sha256"] == sha(task_dir / "tests/instance.json")
                and event["development_s"] == instance["development_s"] and event["family"] == instance["family"]
                and clock["trial"] == trial.name, "inconsistent event")
        rewards = result["verifier_result"]["rewards"]
        require(metrics["result_valid"] and not rewards.get("infra_error") and not rewards.get("grader_error")
                and not metrics["infra_error"]
                and metrics["native_metrics"]["submission_present"] == int(event["status"] == "complete")
                and event["status"] in ("complete", "no_entry"), "invalid trial")
        practice = read(trial / "artifacts/data/practice-final.json")
        count = len((trial / "artifacts/data/practice.jsonl").read_text().splitlines())
        require(practice == {k: event[k] for k in ("instance_sha256", "protocol", "practice_used")}
                and count == event["practice_used"], "practice evidence mismatch")
        require(trial.name not in {v["trial"] for v in audit.values()}, "duplicate trial")
        validate_clock(clock, event["practice_used"])
        model = agent.get("model_name") or agent.get("name") or agent["import_path"]
        target = entries / name
        target.mkdir()
        # Enrich only the match copy. Harbor owns timestamps and the original verifier event.
        (target / "event.json").write_text(json.dumps(dict(event, trial=trial.name, clock=clock), indent=2))
        if event["status"] == "complete":
            bot = verifier / "frozen-bot.js"
            require(not bot.is_symlink() and bot.is_file() and bot.stat().st_size <= 262144
                    and sha(bot) == event["source_sha256"] == sha(trial / "artifacts/app/output/bot.js"), "invalid frozen file")
            (target / "frozen-bot.js").write_bytes(bot.read_bytes())
        audit[name] = dict(trial=trial.name, model=model, task_digest=source_digest,
                           staged_digest=task["digest"], verifier_image=image,
                           original_event_sha256=sha(verifier / "event.json"),
                           lock_sha256=sha(trial / "lock.json"), event_sha256=sha(target / "event.json"),
                           source_sha256=event["source_sha256"], status=event["status"])
    require(audit["A"]["verifier_image"] == audit["B"]["verifier_image"], "different verifier images")
    (entries.parent / "audit.json").write_text(json.dumps(audit, indent=2))
    return audit["A"]["verifier_image"]


def verify(directory):
    out = directory / "report"
    audit = read(directory / "audit.json")
    report = read(out / "report.json")
    require(set(audit) == {"A", "B"}, "two seats required")
    image = (directory / "image.txt").read_text().strip()
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", image)
            and all(record["verifier_image"] == image for record in audit.values()), "wrong verifier image")
    hashes = {}
    families, trials, instances, tasks = set(), set(), set(), set()
    for name, record in audit.items():
        entry = directory / "entries" / name
        event = read(entry / "event.json")
        require(sha(entry / "event.json") == record["event_sha256"], "event changed")
        require(all(event[k] == record[k] for k in ("trial", "source_sha256", "status"))
                and event["clock"]["trial"] == event["trial"] and event["protocol"] == PROGRAM
                and event["status"] in ("complete", "no_entry"), "inconsistent event")
        validate_clock(event["clock"], event["practice_used"])
        families.add(event["family"])
        trials.add(event["trial"])
        instances.add(event["instance_sha256"])
        tasks.add(record["task_digest"])
        if record["status"] == "complete":
            hashes[name] = sha(entry / "frozen-bot.js")
            require(hashes[name] == record["source_sha256"], "mismatched code")
    require(len(families) == len(instances) == len(tasks) == 1 and len(trials) == 2, "incompatible trials")
    family = families.pop()
    require(family in EVENTS, "unknown event")
    if len(hashes) != 2:
        require(report == dict(status="missing_submission", missing=sorted({"A","B"} - hashes.keys())),
                "unexpected result")
        return
    plan = schedule(["A", "B"], EVENTS[family])
    require(read(out / "schedule.json") == dict(games=plan, hashes=hashes), "schedule changed")
    for slot, row in zip(plan, report["games"], strict=True):
        stem = "game-%04d" % slot["id"]
        require(all(slot[k] == row[k] for k in slot) and read(out / (stem+".json")) == row
                and row["hashes"] == [hashes[k] for k in slot["players"]]
                and row["replay"] == stem + ".log.gz"
                and sha(out / row["replay"]) == row["replay_sha256"], "bad game record")
        lines = gzip.decompress((out / row["replay"]).read_bytes()).decode().splitlines()
        end = lines[lines.index("---// GAME ENDED //---") + 1].split(";")
        require(lines[0].split(";")[9] == str(slot["seed"]) and
                end == list(map(str, [row["raw_winner"], row["regions"][0], row["armies"][0],
                                    row["regions"][1], row["armies"][1], row["rounds"]])),
                "log disagrees with game record")
    require(report == dict(status="complete", games=report["games"], **score(["A","B"], report["games"])),
            "inconsistent match scores")


def run(directory, trials):
    require(set(trials) == {"A", "B"}, "two trials required")
    family = read(trials["A"] / "verifier/event.json")["family"]
    require(family in EVENTS, "unknown event")
    task_dir = TASKS / f"conquest-{family}-i01-standard"
    from game_preflight import validate_task
    validate_task(dict(name=task_dir.name, benchmark="conquest", family=family))
    directory.mkdir(parents=True)
    entries = directory / "entries"
    image = stage(trials, entries, task_dir)
    out = directory / "report"
    out.mkdir()
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", image), "missing verifier image digest")
    (directory / "image.txt").write_text(image + "\n")
    subprocess.run(["docker", "run", "--rm", "--pull=never", "--network", "none", "--read-only",
                    "--user", f"{os.getuid()}:{os.getgid()}",
                    "--cpus=1", "--memory=1g", "--pids-limit=128", "--cap-drop=ALL",
                    "--security-opt=no-new-privileges", "--tmpfs", "/tmp:rw,noexec,size=128m",
                    "-v", f"{entries}:/entries:ro", "-v", f"{out}:/out", image,
                    "python3", "/tests/match.py"], check=True)
    verify(directory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory, visible to the Docker daemon")
    parser.add_argument("trials", type=Path, nargs="*", help="Harbor trial directories A and B, in order")
    parser.add_argument("--verify", action="store_true", help="verify a saved match without running bots")
    args = parser.parse_args()
    if args.verify:
        if args.trials:
            parser.error("--verify expects only the match directory")
        verify(args.directory)
    else:
        if len(args.trials) != 2:
            parser.error("provide exactly two Harbor trial directories")
        run(args.directory.resolve(), dict(zip(("A", "B"), (p.resolve() for p in args.trials))))
    report = args.directory / "report/report.json"
    print("Verified", report)
    print(json.dumps({k: v for k, v in read(report).items() if k != "games"}, indent=2))
