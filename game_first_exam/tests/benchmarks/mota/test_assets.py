"""Check both build recipes and exercise the snapshot loader without game files."""

import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))

from prepare_local_assets import make_archive

EXAM = ROOT / "game_first_exam"
BENCH = EXAM / "benchmarks/mota"
TASK = EXAM / "tasks/mota/mota-finale-i01-standard"
LOCK = json.loads((BENCH / "local-assets.json").read_text())


class AssetTests(unittest.TestCase):
    def test_build_and_runtime_use_the_same_snapshot(self):
        self.assertEqual(LOCK["files"], json.loads((BENCH / "sources.json").read_text()))
        self.assertEqual(len(LOCK["files"]), 6)
        self.assertEqual(LOCK["variable"], "MOTA_PATH")
        self.assertFalse(LOCK["single_file"])
        self.assertRegex(LOCK["image"], r"^localhost/game-exam-assets/mota:5184@sha256:[0-9a-f]{64}$")
        copy = f'COPY --from={LOCK["image"]} / /opt/mota/'
        for path in (EXAM / "tests/envs/mota.Dockerfile", TASK / "environment/sim/Dockerfile"):
            recipe = path.read_text()
            self.assertIn(copy, recipe.splitlines())
            self.assertNotIn("h5mota.com", recipe)
        for path in (TASK / "environment/Dockerfile", TASK / "tests/Dockerfile"):
            self.assertNotIn("game-exam-assets", path.read_text())

    def test_newer_release_rejected_before_docker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "main.js").write_bytes(b"main.version = 7988;\n")
            with self.assertRaisesRegex(ValueError, "main.js"):
                make_archive(root, dict(LOCK, files={"main.js": LOCK["files"]["main.js"]}))

    def test_package_only_verified_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sample = root / "main.js"
            lock = dict(LOCK, files={"main.js": hashlib.sha256(b"fixture").hexdigest()})
            with self.assertRaises(FileNotFoundError):
                make_archive(root, lock)
            sample.write_bytes(b"fixture")
            before = make_archive(root, lock)
            sample.chmod(0o755)
            (root / "unrelated.txt").write_bytes(b"unrelated")
            digest, archive = make_archive(root, lock)
            self.assertEqual(before, (digest, archive))
            with tarfile.open(fileobj=io.BytesIO(archive)) as oci:
                manifest = json.load(oci.extractfile("blobs/sha256/" + digest.split(":")[1]))
                layer = manifest["layers"][0]["digest"].split(":")[1]
                with tarfile.open(fileobj=oci.extractfile("blobs/sha256/" + layer)) as files:
                    self.assertEqual(files.getnames(), ["main.js"])
                    self.assertEqual(files.extractfile("main.js").read(), b"fixture")
            sample.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "main.js"):
                make_archive(root, lock)


if __name__ == "__main__":
    unittest.main()
