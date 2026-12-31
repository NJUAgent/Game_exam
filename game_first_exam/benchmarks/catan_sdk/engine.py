"""Build the fixed Catan SDK without importing the host schema registry."""
from pathlib import Path
import subprocess

import instance_schema as schema


def build_runtime():
    base = Path(__file__).resolve().parent
    upstream = schema.SOURCE_URL + "#" + schema.SOURCE_COMMIT
    subprocess.run(["docker", "build", "--build-context", "upstream=" + upstream,
                    "-t", schema.RUNTIME_IMAGE, "-f", base / "Dockerfile.runtime", base], check=True)


if __name__ == "__main__":
    build_runtime()
