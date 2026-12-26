"""Compare fresh single-agent QQSpeed Harbor jobs on the same frozen courses."""

import argparse
import csv
import json
from pathlib import Path
import sys


def order(row):
    return -row["finishes"], row["finish_ticks"], -row["progress_millionths"]


def rank(rows):
    if not rows:
        raise ValueError("empty leaderboard")
    panel = sorted(rows[0]["courses"])
    names = set()
    for row in rows:
        if row["label"] in names or sorted(row["courses"]) != panel or not panel:
            raise ValueError("need unique labels and identical course sets")
        names.add(row["label"])
        courses = row["courses"].values()
        row["finishes"] = sum(int(m["finished"]) for m in courses)
        row["finish_ticks"] = sum(m["race_ticks"] for m in courses if m["finished"])
        row["finish_time_s"] = row["finish_ticks"] / 60 if row["finishes"] else None
        row["progress_millionths"] = sum(
            round(m["progress"] * 1_000_000) for m in courses if not m["finished"]
        )
    for row in rows:
        row["rank"] = 1 + sum(order(other) < order(row) for other in rows)
    return sorted(rows, key=lambda r: (r["rank"], r["label"]))


def read(path):
    return json.loads(path.read_text())


def staged_digest(task, selection):
    from tempfile import TemporaryDirectory
    from game_instructions import Target
    from game_network import stage

    if selection.get("extra_instructions") or selection.get("agent_prompt_template"):
        raise ValueError("the leaderboard requires the original game prompt")
    if selection["exam_digest"] != (task / "DIGEST").read_text().strip():
        raise ValueError("frozen Exam differs from the submitted source")
    who = Target(selection["agent_id"] or None, selection["agent_type"] or None, selection["explicit_type"])
    with TemporaryDirectory() as tmp:
        staged = stage(task, Path(tmp), "restricted", instruction_target=who)
        return (staged / "DIGEST").read_text().strip()


def score(job, expected, label):
    from game_reports import write_harbor_report
    from game_run_status import report_complete
    from grade import grade
    from metric_rules import verify, validate_metrics

    provenance = read(job / "game-provenance.json")
    if provenance["status"] != "complete" or provenance["runtime"]["game_network"] != "restricted":
        raise ValueError("incomplete GameRecords provenance")
    lock = read(job / "lock.json")
    cfg = read(job / "config.json")
    if (
        cfg.get("n_samples") != 1
        or lock["retry"]["max_retries"] != 0
        or read(job / "result.json")["stats"]["n_retries"]
    ):
        raise ValueError("only one attempt allowed")
    report = write_harbor_report(job)
    if not report_complete(report) or not report["trials"]:
        raise ValueError("incomplete results")
    courses = {}
    for trial in report["trials"]:
        name = trial["task"]
        if (
            name not in expected
            or not trial["valid"]
            or trial.get("exception") not in (None, "AgentTimeoutError")
        ):
            raise ValueError("unrecognized or invalid trial")
        task, _, instance = expected[name]
        folder = job / trial["trial"]
        entry = read(folder / "lock.json")
        agent = entry["agent"]
        if (
            entry["task"]["digest"] != staged_digest(task, report["tasks"][name]["instruction"])
            or entry["task"]["name"] != name
            or entry.get("source_trial")
            or entry.get("timeout_multiplier", 1) != 1
            or entry.get("agent_timeout_multiplier") not in (None, 1)
            or agent.get("resume_trajectory")
            or any(
                agent.get(k) is not None
                for k in ("override_timeout_sec", "max_timeout_sec", "load_trajectory")
            )
            or (agent.get("name"), agent.get("model_name")) != (report["agent"], report["model"])
        ):
            raise ValueError("unexpected job identity, budget or frozen task")
        data = folder / "artifacts/data"
        final = read(data / "final.json")
        verify(data, final, instance)
        valid = grade(final, instance, validate_metrics)
        reward = read(folder / "verifier/reward.json")
        if (
            not reward.get("result_valid")
            or reward.get("resource_monitor_missing") != 0
            or reward.get("limits_violation_observed") != 0
            or not valid["result_valid"]
            or any(
                reward[k] != valid[k] or trial[k] != valid[k]
                for k in ("steps", "primary_score", "success", "return")
            )
        ):
            raise ValueError("unverified result or resource record")
        if instance["family"] in courses:
            raise ValueError("duplicate course")
        courses[instance["family"]] = final["metrics"]
    return dict(label=label, agent=report["agent"], model=report["model"], job=job.name, courses=courses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="+", metavar="LABEL=DIR")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    from game_reports import ROOT
    from prepare_games import load_suite

    sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/qqspeed"))
    _, expected = load_suite("qqspeed")
    rows = []
    used = set()
    for item in args.jobs:
        label, sep, value = item.partition("=")
        job = Path(value).resolve()
        if not sep or not label or not label[0].isalnum() or not value or job in used:
            parser.error("use distinct LABEL=JOB_DIR entries")
        used.add(job)
        rows.append(score(job, expected, label))
    rows = rank(rows)
    if args.csv:
        with args.csv.open("x", newline="") as out:
            cols = ["rank", "label", "finishes", "finish_time_s", "progress_millionths"]
            w = csv.DictWriter(out, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(rows, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
