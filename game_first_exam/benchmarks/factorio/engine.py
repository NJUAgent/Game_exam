"""Build the native Factorio and FLE images before starting Harbor."""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from game_schemas import load_schema, register_schemas


def build_images(root):
    register_schemas()
    revision = load_schema("factorio").SOURCE_COMMIT
    upstream = f"game-exam-fle-upstream:{revision}"
    source = "https://github.com/JackHopkins/factorio-learning-environment.git"
    subprocess.run(["docker", "build", "-t", upstream, "-f", "fle/eval/inspect/sandbox/Dockerfile",
                    f"{source}#{revision}"], check=True)
    runtime = root / "game_first_exam/benchmarks/factorio/runtime"
    subprocess.run(["docker", "build", "--build-arg", f"UPSTREAM_IMAGE={upstream}",
                    "-t", f"game-exam-fle:{revision}", str(runtime)], check=True)


if __name__ == "__main__":
    build_images(Path(__file__).resolve().parents[3])
