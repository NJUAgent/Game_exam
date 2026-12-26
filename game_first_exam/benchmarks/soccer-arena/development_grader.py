"""Collect a bounded submission in the offline verifier. Only the referee scores matches."""
import hashlib
import json
from pathlib import Path

import instance_schema


def collect(root, out):
    path = root / "submission/brain.js"
    if (path.parent.is_symlink() or path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= 65536):
        return {"status": "no_entry"}
    source = path.read_bytes()
    try:
        if not source.decode("utf-8").strip():
            return {"status": "no_entry"}
    except UnicodeDecodeError:
        return {"status": "no_entry"}
    (out / "brain.js").write_bytes(source)
    return {"status": "sealed", "source_sha256": hashlib.sha256(source).hexdigest()}


def main():
    out = Path("/logs/verifier")
    instance = Path("/tests/instance.json").read_bytes()
    spec = json.loads(instance)
    instance_schema.validate(spec)
    if spec["family"] == "agent-duel":
        record = collect(Path("/app/output"), out)
        reward = {"submission_received": int(record["status"] == "sealed")}
    else:
        record = {"status": "live"}
        reward = {"session_collected": 1}
    record["instance_sha256"] = hashlib.sha256(instance).hexdigest()
    (out / "submission.json").write_text(json.dumps(record) + "\n")
    (out / "reward.json").write_text(json.dumps(reward) + "\n")


if __name__ == "__main__":
    main()
