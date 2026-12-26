"""Host-side checks using synthetic manifests only. No release key needed."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import pogema_holdouts as pools


class Holdouts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.mount = root / "private"
        self.mount.mkdir()
        self.task = root / "task"
        self.rows = [{"seed": i, "initial": str(i), "layout": str(i)} for i in range(10)]
        data = json.dumps(self.rows, sort_keys=True, separators=(",", ":")).encode()
        self.digest = hashlib.sha256(data).hexdigest()
        for subdir in ("tests", "environment/sim"):
            path = self.task / subdir / "instance.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"num_agents": 16, "initial_state_sha256": self.digest}))
        self.enterContext(patch.object(pools.tc, "task_dir", return_value=self.task))

    def test_order_matters_but_formatting_does_not(self):
        self.assertEqual(pools.verify(16, json.dumps(self.rows, indent=2).encode()), self.digest)
        for rows in (self.rows[::-1], self.rows[:-1], self.rows[1:] + [self.rows[1]]):
            with self.assertRaises(ValueError):
                pools.verify(16, json.dumps(rows).encode())

    def test_verifier_binding_is_checked_separately(self):
        (self.task / "tests/instance.json").write_text(
            json.dumps({"num_agents": 16, "initial_state_sha256": "0" * 64}))
        with self.assertRaisesRegex(ValueError, "tests/instance.json"):
            pools.verify(16, json.dumps(self.rows).encode())

    def test_mount_rejects_missing_or_extra_files_and_restore_never_overwrites(self):
        with self.assertRaises(ValueError):
            pools.check(self.mount)
        for filename in ("16.json", "32.json", "private.key"):
            (self.mount / filename).touch()
        with self.assertRaisesRegex(ValueError, "only"):
            pools.check(self.mount)
        with self.assertRaisesRegex(ValueError, "new directory"):
            pools.restore(self.mount, self.mount / "private.key")


if __name__ == "__main__":
    unittest.main()
