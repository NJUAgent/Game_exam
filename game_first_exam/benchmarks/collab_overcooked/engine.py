"""Build the pinned kitchen bases locally before running the suite."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tomllib


def base_tag(source, revision):
    """Invalidate local bases when their build instructions or dependencies change."""
    inputs = (source / "Dockerfile").read_bytes() + b"\0" + (source / "requirements.txt").read_bytes()
    return f"{revision}-{sha256(inputs).hexdigest()[:12]}"


def build_images(root):
    catalog = tomllib.loads((root / "configs/native_benchmarks/collab-overcooked.toml").read_text())
    revision = catalog["revision"]
    source = root / "game_first_exam/benchmarks/collab_overcooked"
    tag = base_tag(source, revision)
    targets = ["sim", "grader", "role", "codex"]
    for target in targets:
        subprocess.run(["docker", "build", "--build-context", f'upstream={catalog["source"]}#{revision}',
                        "--target", target, "-t", f"game-exam-collab-{target}:{tag}", str(source)], check=True)


if __name__ == "__main__":
    build_images(Path(__file__).resolve().parents[3])
