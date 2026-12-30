"""Load only the locked files from an authorized installation into local Docker."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile

import files_image


def make_archive(root, lock):
    out = io.BytesIO()
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work)
        for name, expected in lock["files"].items():
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Invalid relative asset name")
            source = root if lock["single_file"] else root / name
            if not lock["single_file"] and not source.resolve().is_relative_to(root):
                raise ValueError(f"Asset outside installation: {name}")
            data = source.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Wrong game version or modified file: {name}")
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            dest.chmod(0o644)
        manifest, blobs = files_image.oci_from_files(stage, sorted(lock["files"]))
        digest = files_image.write_archive(lock["image"].split("@")[0], manifest, blobs, out)
    return digest, out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark")
    args = parser.parse_args()
    base = Path(__file__).resolve().parents[1] / "game_first_exam/benchmarks"
    lock = json.loads((base / args.benchmark / "local-assets.json").read_text())
    var = lock["variable"]
    if not os.getenv(var):
        parser.error(f"Set {var} to an authorized installation first.")
    digest, archive = make_archive(Path(os.environ[var]).resolve(), lock)
    if lock["image"].split("@")[-1] != digest:
        raise ValueError("Unexpected local image digest")
    subprocess.run(["docker", "load", "--quiet"], input=archive, check=True)
    subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", lock["image"]], check=True)
    print("Prepared a local simulator dependency. Keep this image and derived images private.")


if __name__ == "__main__":
    main()
