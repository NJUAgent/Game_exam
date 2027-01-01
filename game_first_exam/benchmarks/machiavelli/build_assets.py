"""Use local, digest-checked assets to build a simulator-only data layer."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TAG = "game-exam-machiavelli-data:511b50f0c4c4c6fa"


def build():
    plan = tomllib.loads((ROOT / "configs/game_suites/machiavelli-exam.toml").read_text(encoding="utf-8"))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        inputs = root / "inputs"
        for row in plan["tasks"]:
            task = ROOT / "game_first_exam/tasks/machiavelli" / row["name"]
            instance = json.loads((task / "tests/instance.json").read_bytes())
            data_root = Path(os.environ.get("GAME_EXAM_ASSETS", ROOT / ".local")) / "machiavelli/game_data"
            files = {"game_data/" + name: (data_root / name, digest)
                     for name, digest in instance["native"]["asset_sha256"].items()}
            for name, (path, expected) in files.items():
                target = (inputs / name).resolve()
                if not target.is_relative_to(inputs):
                    raise ValueError("Invalid asset name")
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError(f"Asset digest mismatch for {path.name}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        (root / "Dockerfile").write_text("FROM scratch\nCOPY inputs/ /\n")
        subprocess.run(["docker", "build", "--network", "none", "-t", TAG, tmp], check=True)


if __name__ == "__main__":
    build()
