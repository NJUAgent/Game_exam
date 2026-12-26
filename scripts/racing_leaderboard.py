"""Export one championship cohort from completed GameRecords jobs to website JSON."""
import argparse
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from game_first_exam.benchmarks.llm_racing.metric_rules import score, timed
from game_network import check_agent_hosts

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


def check_event(event, item, verifier):
    """Recompute both sort keys from the frozen run, including partial finishes."""
    tracks = event["tracks"]
    scores = score(tracks)
    if (event["event_version"] != "llm-racing-championship-v1" or event["trial"] != item["trial"]
            or [t["track"] for t in tracks] != TRACKS
            or event["seed"] != 2026 or event["development_limit_s"] != 1800
            or any(event[k] != v or item["native_metrics"][k] != v for k, v in scores.items())):
        raise ValueError("event disagrees with locked championship results")
    entered = event["source_sha256"] is not None
    complete = scores["valid_track_count"] == len(TRACKS)
    expected = "COMPLETE" if complete else "INCOMPLETE" if entered else "NO ENTRY"
    if (event["status"] != expected or (item["status"] == "success") != complete
            or any((row["status"] == "NO ENTRY") == entered for row in tracks)):
        raise ValueError("completion disagrees with Harbor outcome")
    final = read(verifier / "final.json")
    if final["instance_sha256"] != event["instance_sha256"] or final["metrics"] != scores:
        raise ValueError("official metrics disagree with final state")
    if not entered:
        return
    source_hash = hashlib.sha256((verifier / "frozen-driver.js").read_bytes()).hexdigest()
    for row in tracks:
        name = row["track"] + ".json.gz"
        data = (verifier / name).read_bytes()
        if (row["replay"] != name or row["replay_sha256"] != hashlib.sha256(data).hexdigest()
                or row["driverHash"] != source_hash or source_hash != event["source_sha256"]):
            raise ValueError("unbound driver or replay")
        replay = json.loads(gzip.decompress(data))
        result, = replay["classification"]
        header = replay["header"]
        if (header["trackId"] != row["track"] or header["seed"] != event["seed"]
                or header["stateHash"] != row["session_state_hash"]
                or any(row.get(key) != value for key, value in result.items())):
            raise ValueError("event disagrees with native replay")


def race_conditions(item, provenance, instance_sha):
    # Harbor includes the routed agent ID in the staged digest. Compare the source
    # Exam and the delivered text so different agents can race under one set of rules.
    prompt = provenance["instructions"][TASK]
    if (provenance["runtime"]["game_network"] != "restricted" or prompt["extra_instructions"]
            or prompt["source"] != "instruction.md" or prompt["agent_type"] not in ("", "coding")
            or prompt["harbor_instruction_sha256"] != item["harbor_instruction_sha256"]
            or prompt["effective_sha256"] != item["instruction_sha256"]):
        raise ValueError("incompatible championship instruction or network")
    return prompt["exam_digest"], prompt["harbor_instruction_sha256"], instance_sha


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
            if (not item["valid"] or not item["evidence_complete"] or provenance["status"] != "complete" or
                    not provenance.get("runtime_images", {}).get("complete") or not event_path.is_file()):
                rows.append({**row, "status": "INVALID", "official_total_s": None,
                             "reason": item["invalid_reason"] or "incomplete trusted evidence"})
                continue
            e = read(event_path)
            check_event(e, item, trial / "verifier")
            if lock["task"]["digest"] != item["digest"]:
                raise ValueError("championship digest differs from Harbor lock")
            agent_cfg = cfg.get("agent") or {}
            multiplier = cfg.get("agent_timeout_multiplier") or cfg.get("timeout_multiplier", 1)
            check_agent_hosts(agent_cfg.get("extra_allowed_hosts") or [])
            if (multiplier != 1 or agent_cfg.get("override_timeout_sec") not in (None, 1800)
                    or (agent_cfg.get("max_timeout_sec") or 1800) < 1800
                    or agent_cfg.get("mcp_servers")):
                raise ValueError("nonstandard agent budget or external tools in championship job")
            conditions = race_conditions(item, provenance, e["instance_sha256"])
            versions.add(conditions)
            row["exam_digest"] = conditions[0]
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
