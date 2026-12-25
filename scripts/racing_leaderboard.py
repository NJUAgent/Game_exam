"""Export one championship cohort from completed GameRecords jobs to website JSON."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game_first_exam.benchmarks.llm_racing.metric_rules import timed

TASK = "llm-racing-championship-i01-standard"
TRACKS = ["monaco", "silverstone", "portimao", "barcelona", "spa", "proto-ring"]


def read(path):
    return json.loads(path.read_text())


def rank(rows):
    ranked, no_entry, invalid = [], [], []
    for source in rows:
        row = {**source, "rank": None, "mean_valid_lap_s": None}
        if row["status"] == "INVALID":
            invalid.append(row)
            continue
        if row["status"] == "NO ENTRY":
            for track in row.get("tracks", []):
                if timed(track) or track["status"] != "NO ENTRY":
                    raise ValueError("inconsistent no-entry record")
            no_entry.append(row)
            continue
        if row["status"] not in {"COMPLETE", "INCOMPLETE"}:
            raise ValueError("unrecognized championship status")
        times = [track["lapTime"] for track in row["tracks"] if timed(track)]
        if len(times) != row["valid_track_count"]:
            raise ValueError("valid laps disagree with the championship count")
        if times:
            row["mean_valid_lap_s"] = math.fsum(times) / len(times)
        ranked.append(row)

    def ranking_key(row):
        mean = row["mean_valid_lap_s"]
        return (-row["valid_track_count"], math.inf if mean is None else mean)

    ranked.sort(key=ranking_key)
    previous = None
    for position, row in enumerate(ranked, 1):
        key = ranking_key(row)
        if previous != key:
            place = position
        row["rank"] = place
        previous = key
    return {"ranked": ranked, "no_entry": no_entry, "invalid": invalid}


def export(jobs):
    rows, versions, registered = [], set(), set()
    for job in jobs:
        summary = read(job / "game-report/summary.json")
        provenance = read(job / "game-provenance.json")
        for item in summary["trials"]:
            if item["task"] != TASK:
                continue
            trial = job / item["trial"]
            lock = read(trial / "lock.json")
            event_path = trial / "verifier/event.json"
            native = read(trial / "result.json")
            cfg = native["config"]
            agent = lock["agent"]
            info = native.get("agent_info") or {}
            row = {"job": job.name, "trial": trial.name, "agent": summary["agent"], "model": summary["model"],
                   "task_digest": item["digest"], "model_usage": item["model_usage"],
                   "agent_version": info.get("version"), "model_info": info.get("model_info"), "effort": (agent.get("kwargs") or {}).get("reasoning_effort"),
                   "configuration_sha256": hashlib.sha256(json.dumps(agent, sort_keys=True).encode()).hexdigest(),
                   "image_provenance": f"{job.name}/runtime-images.json"}
            if (not item["valid"] or provenance["status"] != "complete" or
                    not provenance.get("runtime_images", {}).get("complete") or not event_path.is_file()):
                rows.append({**row, "status": "INVALID", "official_total_s": None,
                             "reason": item["invalid_reason"] or "incomplete trusted evidence"})
                continue
            e = read(event_path)
            if (e["event_version"] != "llm-racing-championship-v1" or e["trial"] != trial.name
                    or [t["track"] for t in e["tracks"]] != TRACKS
                    or e["seed"] != 2026 or e["development_limit_s"] != 1800
                    or any(e[k] != item["native_metrics"][k] for k in ("valid_track_count", "official_total_s"))):
                raise ValueError("event disagrees with locked championship results")
            if e["status"] == "COMPLETE" and item["status"] != "success":
                raise ValueError("completion disagrees with Harbor outcome")
            agent_cfg = cfg.get("agent") or {}
            multiplier = cfg.get("agent_timeout_multiplier") or cfg.get("timeout_multiplier", 1)
            if (multiplier != 1 or agent_cfg.get("override_timeout_sec") not in (None, 1800)
                    or (agent_cfg.get("max_timeout_sec") or 1800) < 1800
                    or agent_cfg.get("extra_allowed_hosts") or agent_cfg.get("mcp_servers")):
                raise ValueError("nonstandard agent budget or external tools in championship job")
            versions.add((item["digest"], e["instance_sha256"]))
            key = (row["agent"], row["model"], row["configuration_sha256"])
            if key in registered:
                raise ValueError("multiple scored attempts for one configuration; supply the preregistered job")
            registered.add(key)
            rows.append({**row, **e, "evidence": f"{job.name}/{trial.name}/verifier/"})
    if len(versions) > 1:
        raise ValueError("separate the different race conditions into distinct tables")
    if not rows:
        raise ValueError("no championship trial in input")
    return {"schema": "llm-racing-leaderboard/2.0", "unit": "s",
            "ranking": [{"field": "valid_track_count", "direction": "descending"},
                        {"field": "mean_valid_lap_s", "direction": "ascending"}],
            **rank(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(export(args.jobs), indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
