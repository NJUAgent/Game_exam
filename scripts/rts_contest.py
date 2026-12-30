"""Compare trusted RTS Harbor trials, or schedule their sealed programs offline."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "game_first_exam/benchmarks/rtsarena"
TASK = ROOT / "game_first_exam/tasks/rtsarena/rts-arena-duel-i01-standard"
sys.path.insert(0, str(BENCH))
from metric_rules import score


def read(path):
    return json.loads(path.read_bytes())


def verified_event(folder, entries, *, paired=False):
    """Bind every scored row to its recorded game, including the offline viewer."""
    event = read(folder / "event.json")
    manifest = [{k: e[k] for k in ("trial", "sha256", "instance_sha256")} for e in entries]
    if event["protocol"] != "rts-arena-program/1.0" or event["entries"] != manifest:
        raise ValueError("entry mismatch")
    summary = score(event["games"], paired=paired)
    if summary != event["scores"]:
        raise ValueError("event score mismatch")
    for i, row in enumerate(event["games"], start=1):
        game = folder / f"game-{i:02}"
        if read(game / "match.json") != dict(row, entries=manifest):
            raise ValueError(f"{game.name}: inconsistent match")
        expected = {
            name: hashlib.sha256((game / name).read_bytes()).hexdigest()
            for name in ("log.jsonl", "result.json", "replay.html")
        }
        if row["artifacts"] != expected:
            raise ValueError(f"{game.name}: altered match artifacts")
        result = read(game / "result.json")
        if (result["tick"] != row["ticks"] or
                (not row["faults"] and result["hash"] != row["hash"]) or
                (row["end"] in ("destroyed", "resign") and row["winner"] is not None
                 and result["winnerTeam"] != row["winner"])):
            raise ValueError(f"{game.name}: inconsistent native result")
    return summary


def require_monitor_clock(trial, result, clock, summary, samples, events):
    """RCB rounds its wall clock to centiseconds. Harbor retains microseconds."""
    phase = result.agent_execution
    if (not phase or not phase.started_at or not phase.finished_at or not result.started_at
            or not result.verifier or not result.verifier.started_at):
        raise ValueError(f"{trial.name}: missing Harbor resource monitor timing")
    start, end = phase.started_at.timestamp(), phase.finished_at.timestamp()
    if (clock.get("started"), clock.get("ended")) != (start, end) or start > end:
        raise ValueError(f"{trial.name}: resource monitor clock differs from Harbor")
    lo, hi = summary.get("started"), summary.get("ended")
    times = [s.get("t") for s in samples]
    starts = [e.get("t") for e in events if e.get("event") == "start"]
    seals = [e.get("t") for e in events if e.get("event") == "seal"]
    if (len(starts) != 1 or len(seals) != 1
            or any(type(t) not in (int, float) for t in (lo, hi, *starts, *seals, *times))
            or not round(result.started_at.timestamp(), 2) <= lo <= round(start, 2)
            or not round(end, 2) <= hi <= seals[0] <= round(result.verifier.started_at.timestamp(), 2)
            or not lo <= starts[0] <= times[0]
            or not times[-1] <= hi
            or not all(a < b for a, b in zip(times, times[1:]))):
        raise ValueError(f"{trial.name}: resource monitor samples outside the trial window or out of order")


def require_monitor(trial, enforced, clock, *, receipt_required):
    """Check retained monitor artifacts against the independent verifier's record."""
    from harbor.models.trial.result import TrialResult
    from program_clock import MONITOR_ARTIFACT, MONITOR_DIR, RECEIPT, monitor_binding
    from rcb_monitor import rcb_limits
    from write_task_results import load_json

    transfers = [m for m in read(trial / "artifacts/manifest.json")
                 if m.get("service") == MONITOR_ARTIFACT["service"]]
    if (len(transfers) != 1 or transfers[0].get("status") != "ok"
            or transfers[0].get("source") != MONITOR_ARTIFACT["source"]
            or transfers[0].get("destination") != str(MONITOR_DIR)):
        raise ValueError(f"{trial.name}: missing resource monitor collection")

    raw = trial / MONITOR_DIR
    summary, samples, events = rcb_limits.load_record(raw)
    if not isinstance(summary, dict) or summary.get("sealed") is not True or not samples:
        raise ValueError(f"{trial.name}: missing or unsealed resource monitor evidence")
    if any(not isinstance(s, dict) or not isinstance(s.get("scope"), dict)
           or not isinstance(s.get("containers"), list) for s in samples):
        raise ValueError(f"{trial.name}: malformed resource monitor samples")
    limits = load_json(trial / "verifier/resource_limits.json")
    monitor = limits.get("monitor") or {}
    for record in (summary, monitor):
        count = record.get("n_samples") if isinstance(record, dict) else None
        if type(count) is not int or count != len(samples):
            raise ValueError(f"{trial.name}: inconsistent resource monitor sample count")

    result = TrialResult.model_validate_json((trial / "result.json").read_bytes())
    require_monitor_clock(trial, result, clock, summary, samples, events)
    meta = load_json(raw / "meta.json")
    caps = read(TASK / "tests/rcb_limits.json")
    if (summary.get("enforce") != enforced or summary.get("tolerance") != limits.get("tolerance")
            or meta.get("format") != rcb_limits.FORMAT or limits.get("format") != rcb_limits.FORMAT
            or any(summary.get(k) != monitor.get(k) for k in ("started", "ended"))
            or any(meta.get(k) != summary.get(k) for k in ("started", "enforce", "tolerance"))
            or any(r.get("limits") != caps for r in (meta, summary, limits))
            or rcb_limits.record_problems(summary, samples, events, caps)):
        raise ValueError(f"{trial.name}: inconsistent resource monitor evidence")

    # Older Harbor jobs have neither a trial UUID in the sealed clock nor a
    # collection receipt. Never synthesize a receipt from files at ranking time.
    receipt = trial / RECEIPT
    if receipt_required or "trial_id" in clock or receipt.exists():
        if (clock.get("trial_id") != str(result.id)
                or load_json(receipt) != monitor_binding(trial, result.config.job_id, result.id)):
            raise ValueError(f"{trial.name}: missing or mismatched resource monitor receipt")

    peaks = rcb_limits.peaks(samples)
    violations = rcb_limits.violations(samples, caps, events, rcb_limits.tolerance_of(summary))
    rewards = result.verifier_result.rewards
    if (peaks != summary.get("peaks") or peaks != limits.get("peaks")
            or any(rewards.get("peak_" + k) != v for k, v in peaks.items())
            or violations != summary.get("violations") or violations != limits.get("over_caps")
            or int(bool(violations)) != rewards.get("limits_violation_observed")
            or rcb_limits.backstop(events) != limits.get("backstop")):
        raise ValueError(f"{trial.name}: resource monitor measurements differ from verifier")


def require_audit(trial, job_id, row, clock):
    """A usable native score alone does not qualify a trial for a contest."""
    from game_run_status import report_complete
    from write_task_results import load_json

    # Check both the original audit and fresh evidence. Neither can override the other.
    if row["evidence_complete"] is not True or row["evidence_gaps"]:
        raise ValueError(f"{trial.name}: incomplete audit: {row['evidence_gaps']}")

    provenance = load_json(trial.parent / "game-provenance.json")
    report = load_json(trial.parent / "game-report/summary.json")
    if (not report_complete(provenance) or provenance.get("status") != "complete"
            or not report_complete(report) or report.get("complete") is not True
            or report.get("job_id") != job_id
            or provenance.get("runtime", {}).get("resource_enforcement_requested") != row["resource_enforced"]):
        raise ValueError(f"{trial.name}: missing or incomplete GameRecords audit")

    trials = report.get("trials")
    if not isinstance(trials, list) or not all(isinstance(r, dict) for r in trials):
        raise ValueError(f"{trial.name}: invalid trial audit")
    saved = [r for r in trials if r.get("trial") == trial.name]
    fields = ("task", "score_valid", "evidence_complete", "evidence_gaps",
              "resource_monitor_missing", "resource_enforced")
    if len(saved) != 1 or any(saved[0].get(k) != row[k] for k in fields):
        raise ValueError(f"{trial.name}: missing or incomplete trial audit")

    # The frozen report records the hook independently of the files under the trial.
    # Removing the receipt and the UUID cannot turn a new trial into an archived one.
    code = provenance.get("report_code_sha256")
    if not isinstance(code, dict) or not code or code != report.get("report_code_sha256"):
        raise ValueError(f"{trial.name}: inconsistent GameRecords audit fingerprints")
    require_monitor(trial, row["resource_enforced"], clock, receipt_required="scripts/program_clock.py" in code)


def entry(trial):
    from game_conditions import report_record
    from game_evidence import delivery_record, finished_job, read_job
    from game_network import validate
    from game_preflight import validate_task
    from game_reports import summarize_trial
    from game_runtime import frozen_instance_metadata

    trial = trial.resolve()
    config, lock, attempts = read_job(trial.parent)
    job = finished_job(trial.parent, len(lock.trials))
    plan = attempts.get(trial.name)
    if plan is None or plan.task.name != TASK.name:
        raise ValueError("expected a completed RTS Arena trial")
    exam = validate_task(None, plan.task.path, prepared=True)
    validate(exam.path, exam.config)
    delivery = delivery_record(exam.path, exam.config, config)
    if (delivery.get("exam_digest") != (TASK / "DIGEST").read_text().strip()
            or delivery["source_sha256"] != hashlib.sha256((TASK / "instruction.md").read_bytes()).hexdigest()
            or exam.instance != read(TASK / "tests/instance.json")):
        raise ValueError("different frozen RTS exam")
    record = report_record(exam.instance, exam.mode, plan.task.digest)
    record.update(frozen_instance_metadata(exam.instance))
    row = summarize_trial(trial / "result.json", require_output=True, planned=plan,
                          record=record, job_id=str(job.id))
    if not row["score_valid"]:
        raise ValueError(f"invalid trial: {row['invalid_reason']}")
    data = read(trial / "artifacts/data/entry.json")
    final = read(trial / "verifier/final.json")
    if (data["trial"] != trial.name or not isinstance(data.get("clock"), dict)
            or data["clock"].get("trial") != trial.name
            or data["instance_sha256"] != record["instance_sha256"]
            or data["protocol"] != exam.instance["program_protocol"]
            or data["sealed"] is not True
            or final["submission_sha256"] != data["sha256"]):
        raise ValueError("wrong task or trial")
    require_audit(trial, str(job.id), row, data["clock"])
    if data["sha256"] is not None and data["sha256"] != hashlib.sha256(data["source"].encode()).hexdigest():
        raise ValueError("controller changed")
    return data, (delivery["harbor_instruction_sha256"], delivery["agent_prompt_template"])


def checked_entries(trials):
    checked = [entry(trial) for trial in trials]
    if not checked or any(key != checked[0][1] for _, key in checked):
        raise ValueError("require a single delivered RTS instruction")
    if len({data["trial"] for data, _ in checked}) != len(checked):
        raise ValueError("duplicate trial")
    return [data for data, _ in checked]


def ranking(trials):
    rows = []
    for trial, data in zip(trials, checked_entries(trials)):
        metrics = read(trial / "verifier/metrics.json")
        if not metrics["result_valid"] or metrics["infra_error"]:
            raise ValueError("invalid trial")
        if data["sha256"] is None:
            if (
                metrics["status"] != "NO_ENTRY"
                or metrics["primary_score"] != 0
                or data["source"]
            ):
                raise ValueError("inconsistent no entry")
            rows.append(
                dict(
                    trial=data["trial"],
                    status="NO_ENTRY",
                    rank=None,
                    weighted_win_rate=0,
                )
            )
            continue
        summary = verified_event(trial / "verifier/solo", [data])
        if (
            metrics["status"] != "GRADED"
            or metrics["steps"] != 12
            or metrics["success"] != int(not summary["technical_losses"])
            or summary != metrics["native_metrics"]
            or metrics["primary_score"] != summary["weighted_win_rate"]
        ):
            raise ValueError("score mismatch")
        rows.append(
            dict(trial=data["trial"], status="GRADED", sha256=data["sha256"], **summary)
        )
    rows.sort(key=lambda row: (row["status"] == "NO_ENTRY", -row["weighted_win_rate"]))
    for i, row in enumerate(rows):
        if row["status"] == "GRADED":
            row["rank"] = (
                i + 1
                if not i or row["weighted_win_rate"] != rows[i - 1]["weighted_win_rate"]
                else rows[i - 1]["rank"]
            )
    return rows


def pair(trials, out, image):
    if len(trials) != 2:
        raise ValueError("supply exactly two independent trials")
    entries = checked_entries(trials)
    if entries[0]["trial"] == entries[1]["trial"] or not all(
        e["sha256"] for e in entries
    ):
        raise ValueError("two independent submissions required")
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as directory:
        for label, data in zip("AB", entries):
            (Path(directory) / f"{label}.json").write_text(json.dumps(data))
        cmd = [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--network",
            "none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--cpus",
            "2",
            "--memory",
            "1g",
            "--pids-limit",
            "64",
            "--tmpfs",
            "/tmp",
            "--user",
            f"{os.getuid()}:{os.getgid()}",
            "-v",
            f"{BENCH}:/srv:ro",
            "-v",
            f"{directory}:/entries:ro",
            "-v",
            f"{out}:/results",
            "-w",
            "/srv",
            image,
            "python",
            "tournament.py",
            "/entries/A.json",
            "/entries/B.json",
            "--out",
            "/results/paired",
        ]
        subprocess.run(cmd, check=True, timeout=1200)
    return verified_event(out / "paired", entries, paired=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["solo", "pair"])
    p.add_argument("trials", type=Path, nargs="+")
    p.add_argument("--out", type=Path)
    p.add_argument("--image", default="game-tests:rtsarena")
    args = p.parse_args()
    if args.mode == "pair" and args.out is None:
        p.error("pair needs --out")
    try:
        result = (ranking(args.trials) if args.mode == "solo"
                  else pair(args.trials, args.out, args.image))
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
