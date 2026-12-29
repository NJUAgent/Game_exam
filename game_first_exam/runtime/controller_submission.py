"""Check and hash the single controller file without importing it."""
import hashlib
import json
import os
from pathlib import Path
import stat

MAX_SOURCE = 1024 * 1024


def read_controller(path):
    # The final component is untrusted. Do not open through links or block on FIFOs.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= MAX_SOURCE:
            raise ValueError("controller.py must be a nonempty regular file up to 1 MiB")
        data = source.read(MAX_SOURCE + 1)
        if not 0 < len(data) <= MAX_SOURCE:
            raise ValueError("controller.py exceeds the submission limit")
        return data


if __name__ == "__main__":
    logs = Path("/logs/verifier")
    try:
        data = read_controller(Path("/app/output/controller.py"))
        compile(data, "controller.py", "exec")
    except (OSError, SyntaxError, ValueError, RecursionError) as exc:
        print(f"Controller validation failed: {exc}")
        valid = 0
    else:
        (logs / "controller.sha256").write_text(hashlib.sha256(data).hexdigest() + "\n")
        valid = 1
    (logs / "reward.json").write_text(json.dumps({"success": valid, "submission_valid": valid, "infra_error": 0}) + "\n")
