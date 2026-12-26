"""Grade the frozen file inside the detached verifier using the native engine."""
import json
import os
import stat
from pathlib import Path

from adapter import ENGINE, PROTOCOL, SOURCE_LIMIT, digest, drive
from metric_rules import score
from render import render


def submission(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return b""
    except OSError as exc:
        import errno
        if exc.errno == errno.ELOOP:
            return b""
        raise
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > SOURCE_LIMIT:
        os.close(fd)
        return b""
    with os.fdopen(fd, "rb") as f:
        raw = f.read(SOURCE_LIMIT + 1)
        try:
            raw.decode("utf-8")
        except UnicodeError:
            return b""
        return raw if len(raw) <= SOURCE_LIMIT else b""


def select(final, baseline, evidence):
    if not final.strip() or final == baseline:
        return b"", "no_entry"
    latest = evidence["last_source"].encode()
    if (evidence["clock"]["exception"] and digest(final) not in evidence["clean"]
            and latest and digest(latest) in evidence["clean"]):
        return latest, "last_clean_practice"
    return final, "final_file"


def grade(instance_path, data, submitted, out):
    from submission_config import validate_instance

    cfg = validate_instance(json.loads(instance_path.read_text()))
    release = json.loads((instance_path.parent / "SOURCE.json").read_text())
    if cfg["engine_commit"] != release["commit"] or cfg["submission_files"] != ["driver.js"]:
        raise ValueError("inconsistent submission or engine binding")
    ev = json.loads((data / "final.json").read_text())
    if ev["protocol"] != PROTOCOL or ev["instance_sha256"] != digest(instance_path.read_bytes()):
        raise ValueError("inconsistent sealed instance")
    raw = submission(submitted)
    source, reason = select(raw, (ENGINE / "kit/baseline-driver.js").read_bytes(), ev)
    output_sha = digest(source) if source else None
    if digest((ENGINE / "native/car.json").read_bytes()) != release["car_sha256"]:
        raise ValueError("car differs from frozen release")
    records = []
    if source:
        (out / "frozen-driver.js").write_bytes(source)
    for track in cfg["official_tracks"]:
        if digest((ENGINE / "tracks" / (track + ".json")).read_bytes()) != release["track_sha256"][track]:
            raise ValueError("circuit differs from frozen release")
        if not source:
            records.append({"track": track, "status": "NO ENTRY", "lap": None, "lapTime": None})
            continue
        result = drive(source, "official", track, cfg["seed"], out)
        row, = result["classification"]
        if (row["driverHash"] != output_sha or result["session"]["seed"] != cfg["seed"]
                or result["trackId"] != track):
            raise ValueError("native result binding failed")
        replay = track + ".json.gz"
        records.append({**row, "track": track, "session_state_hash": result["stateHash"],
                        "track_hash": result["trackHash"], "car_hash": result["carHash"],
                        "sim_version": result["simVersion"], "replay": replay,
                        "replay_sha256": digest((out / replay).read_bytes())})
    scores = score(records)
    valid = scores["official_total_s"] is not None
    clock = ev["clock"]
    instance_sha = digest(json.dumps(cfg, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
    event = {"event_version": cfg["env_id"], "protocol": PROTOCOL, "trial": clock["trial"],
             "instance_sha256": instance_sha, "selection": reason,
             "submitted_sha256": digest(raw) if raw else None, "source_sha256": output_sha,
             "seed": cfg["seed"], "practice_used": ev["practice_used"],
             "development_limit_s": cfg["development_s"], "engine_commit": release["commit"],
             "car_sha256": release["car_sha256"], "track_sha256": release["track_sha256"],
             "dependency_lock_sha256": release["runtime_npm_lock_sha256"],
             "build_wall_s": clock["ended"] - clock["started"], "tracks": records,
             **scores, "status": "COMPLETE" if valid else "NO ENTRY" if not source else "INCOMPLETE"}
    if source:
        render(out, records)
    (out / "event.json").write_text(json.dumps(event, indent=2, allow_nan=False))
    final = {"schema": cfg["protocol"], "benchmark": cfg["benchmark"], "family": cfg["family"],
             "instance_sha256": instance_sha, "success": valid, "result_valid": True,
             "reason": "submission_evaluated", "metrics": scores,
             "submission_sha256": {"driver.js": event["submitted_sha256"]} if raw else {}}
    (out / "final.json").write_text(json.dumps(final, indent=2, allow_nan=False))
    return {"success": int(valid), "steps": len(records) if source else 0,
            "infra_error": 0, "result_valid": True, "primary_score": scores["valid_track_count"],
            "primary_metric": "valid_track_count", "native_metrics": scores}


def main():
    out = Path("/logs/verifier")
    try:
        metrics = grade(Path("/tests/instance.json"), Path("/data"), Path("/app/output/driver.js"), out)
    except Exception as exc:
        metrics = {"success": 0, "result_valid": False, "infra_error": 1,
                   "error_category": "evidence", "error": str(exc)}
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    rewards = {k: v for k, v in metrics.items() if type(v) in (float, int)}
    rewards.update(result_valid=int(metrics["result_valid"]), graded_by_submission=1)
    (out / "reward.json").write_text(json.dumps(rewards))
    if metrics["infra_error"]:
        raise SystemExit(metrics["error"])
    (out / "reward.txt").write_text(str(metrics["success"]) + "\n")


if __name__ == "__main__":
    main()
