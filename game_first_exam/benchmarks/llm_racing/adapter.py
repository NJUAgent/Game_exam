"""Each call passes one source string to a fresh native QuickJS worker on stdin."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ENGINE = Path(os.environ.get("RACING_ENGINE", "/srv/racing"))
PROTOCOL = "llm-racing-program/1.0"
SOURCE_LIMIT = 256 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def drive(source, operation, track, seed, output=None, timeout=120):
    result = subprocess.run(
        ["node", "worker.cjs", operation, track, str(seed), str(output or "")],
        cwd=ENGINE, input=source, capture_output=True, timeout=timeout, check=True,
    )
    return json.loads(result.stdout)
