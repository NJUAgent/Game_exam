"""Use local, digest-checked assets to build a simulator-only data layer."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import tomllib

from instance_schema import validate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TAG = "game-exam-opus-magnum-data:a1f808199ba001a5"


def build():
    plan = tomllib.loads((ROOT / "configs/game_suites/opus-magnum-exam.toml").read_text())
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        inputs = root / "inputs"
        hashes = {}
        for row in plan["tasks"]:
            task = ROOT / "game_first_exam/tasks/opus-magnum" / row["name"]
            instance = json.loads((task / "tests/instance.json").read_bytes())
            validate(instance)
            puzzle = HERE / "puzzles" / (instance["env_id"] + ".puzzle")
            target = (inputs / (row["name"] + ".puzzle")).resolve()
            if not target.is_relative_to(inputs):
                raise ValueError("Invalid asset name")
            data = puzzle.read_bytes()
            if hashlib.sha256(data).hexdigest() != instance["native"]["puzzle_sha256"]:
                raise ValueError(f"Asset digest mismatch for {puzzle.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            hashes[target.name] = instance["native"]["puzzle_sha256"]
        manifest = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
        if hashlib.sha256(manifest).hexdigest()[:16] != TAG.split(":")[-1]:
            raise ValueError("Puzzle set does not match the pinned data image")
        (root / "Dockerfile").write_text("FROM scratch\nCOPY inputs/ /\n")
        subprocess.run(["docker", "build", "--network", "none", "-t", TAG, tmp], check=True)


if __name__ == "__main__":
    build()
