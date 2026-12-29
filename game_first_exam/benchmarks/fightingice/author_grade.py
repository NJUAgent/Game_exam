"""Offline verifier for the last accepted practice, not the tournament score."""
import base64
import hashlib
import json
from pathlib import Path

from instance_schema import validate


def grade(entry, instance):
    validate(instance)
    if entry["instance"] != instance:
        raise ValueError("selection from another Arena exam")
    if entry["practice_id"] is None:
        return 0
    files = entry["files"]
    if (type(entry["practice_id"]) is not int or entry["practice_id"] < 1
            or "controller.py" not in files or len(files) > 1024):
        raise ValueError("invalid selected practice")
    total = 0
    hashes = {}
    for name, encoded in files.items():
        data = base64.b64decode(encoded, validate=True)
        total += len(data)
        if (any(p in ("", ".", "..") for p in name.split("/")) or "\\" in name
                or total > 64 * 1024 * 1024):
            raise ValueError("invalid sealed bundle")
        hashes[name] = hashlib.sha256(data).hexdigest()
    if hashes != entry["sha256"]:
        raise ValueError("selection differs from practiced code")
    return 1


if __name__ == "__main__":
    score = grade(json.loads(Path("/data/entry.json").read_bytes()),
                  json.loads(Path("/tests/instance.json").read_bytes()))
    Path("/logs/verifier/reward.json").write_text(json.dumps({"success": score, "submission_accepted": score}))
