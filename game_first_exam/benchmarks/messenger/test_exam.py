"""Local MESSENGER scoring and delivery regressions. Run with the Harbor test environment."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("messenger-program-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_incomplete_controller_schedule(self):
        from metric_rules import grade_rows
        with self.assertRaises(ValueError):
            grade_rows(INSTANCE, [])

    def test_regular_file_only(self):
        from collect import freeze
        with tempfile.TemporaryDirectory() as tmp:
            incoming, sealed = Path(tmp) / "in.py", Path(tmp) / "solution.py"
            self.assertEqual(freeze(incoming, sealed), "missing")
            incoming.write_bytes(b"pass\n")
            self.assertEqual(freeze(incoming, sealed), hashlib.sha256(b"pass\n").hexdigest())
            incoming.write_bytes(b"changed\n")
            self.assertEqual(sealed.read_bytes(), b"pass\n")
            link = Path(tmp) / "link"
            link.symlink_to(incoming)
            self.assertEqual(freeze(link, sealed), "missing")
            self.assertFalse(sealed.exists())

    def test_docker_stops_before_delivery(self):
        import asyncio
        from types import SimpleNamespace
        from unittest.mock import patch
        from game_docker import GameDockerEnvironment, DockerEnvironment
        env = object.__new__(GameDockerEnvironment)
        env.environment_dir = TASK / "environment"
        events = []

        async def execute(_env, command, *, service, **_):
            events.append(service)
            return SimpleNamespace(return_code=0)

        async def download(path, dest, *, service):
            self.assertEqual((path, service), ("/app/output/", "main"))
            dest.mkdir()
            (dest / "solution.py").write_bytes(b"answer")
            (dest / "ignore.py").write_bytes(b"not a submission")

        async def cp(args, **_):
            self.assertEqual(args[0], "cp")
            self.assertEqual(Path(args[1]).read_bytes(), b"answer")
            self.assertEqual(args[2], "sim:/incoming/solution.py")
            events.append("sealed")

        env.service_download_dir = download
        env._run_docker_compose_command = cp
        hooks = tc.task_toml(TASK)["verifier"]["collect"]
        with patch.object(DockerEnvironment, "service_exec", new=execute):
            with self.assertRaises(RuntimeError):
                asyncio.run(env.service_exec(**hooks[-1]))
            for hook in hooks[1:]:
                asyncio.run(env.service_exec(**hook))
        self.assertEqual(events, ["main", "sealed", "sim"])



if __name__ == "__main__":
    unittest.main()
