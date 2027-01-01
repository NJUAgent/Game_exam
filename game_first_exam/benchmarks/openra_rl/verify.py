"""Check the standard verdict against all independently collected episode records."""
import hashlib
import json
from pathlib import Path

from grade import grade
from match_evidence import check_replay, replay_path
from metric_rules import grade_rows, validate_metrics


def verify(instance, final, raw, directory=Path("/evidence")):
    result = grade(final, instance, validate_metrics)
    if result["infra_error"]:
        raise ValueError("Invalid game result")
    rows = [json.loads(line) for line in raw.splitlines()]
    metrics = grade_rows(instance, rows)
    for row in rows:
        group, seed = row["group"], row["seed"]
        replay = replay_path(directory, group, seed)
        if check_replay(replay, group, seed, row.get("result")) != row["replay_sha256"]:
            raise ValueError("Native recording and sealed match disagree")
    if result["native_metrics"] != {**metrics, "evidence_sha256": hashlib.sha256(raw).hexdigest()}:
        raise ValueError("Sealed metrics and native episodes disagree")
    rewards = {k: v for k, v in result.items() if isinstance(v, (int, float))}
    return result, {**rewards, **metrics}


if __name__ == "__main__":
    out = Path("/logs/verifier")
    try:
        result, rewards = verify(json.loads(Path("/tests/instance.json").read_bytes()),
                                 json.loads(Path("/data/final.json").read_bytes()),
                                 Path("/evidence/results.jsonl").read_bytes())
    except Exception:
        (out / "reward.json").write_text('{"infra_error":1,"result_valid":false,"success":0}\n')
        raise
    (out / "metrics.json").write_text(json.dumps(result, allow_nan=False) + "\n")
    (out / "reward.json").write_text(json.dumps(rewards, allow_nan=False) + "\n")
    (out / "reward.txt").write_text(str(result["success"]) + "\n")
