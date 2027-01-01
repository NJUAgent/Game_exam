"""Local OpenRA-RL scoring and delivery regressions. Run with the Harbor test environment."""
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

TASK = tc.task_dir("openra-rl-program-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_probe_and_cutoff_tick(self):
        from metric_rules import check_row
        mounts = (HERE / "compose.yaml").read_text().splitlines()
        line, = [s for s in mounts if ":/benchmark-instance.json:ro" in s]
        source = line.split(":/benchmark-instance.json")[0].strip()[2:]
        self.assertEqual((HERE / source).resolve(), TASK / "environment/sim/instance.json")
        row = dict(group="normal", seed=9011, program_sha256="a" * 64, replay_sha256="b" * 64,
                   ticks=30000, win=True, result="win", kd_ratio=0, kills_cost=0, deaths_cost=0,
                   assets_value=0, cash=0)
        self.assertEqual(check_row(row, "normal", 9011, "a" * 64, 30000), "win")
        row["ticks"] += 1
        with self.assertRaises(ValueError):
            check_row(row, "normal", 9011, "a" * 64, 30000)

    def test_native_terminal_during_callback(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        import program
        game = Mock()
        game.step.side_effect = ConnectionError("reader stopped")
        frame = SimpleNamespace(tick=101, done=True, result="lose")
        game._reward_fn.compute_all.return_value = (0.0, None)
        native = Mock()
        native.observation_to_dict.return_value = {"done": True, "tick": 101, "result": "lose"}
        with patch.object(program.asyncio, "run_coroutine_threadsafe") as observe, \
                patch.dict(sys.modules, {"openra_env.server.bridge_client": native}):
            observe.return_value.result.return_value = frame
            self.assertIs(program.step_or_terminal(game, [], 100), game._build_observation.return_value)
            game._build_observation.assert_called_once_with(native.observation_to_dict.return_value, 0.0, None)
            for tick, done, result in ((99, True, "lose"), (101, False, ""), (101, True, "unknown")):
                frame.tick, frame.done, frame.result = tick, done, result
                with self.assertRaises(ConnectionError):
                    program.step_or_terminal(game, [], 100)
            self.assertEqual(game._build_observation.call_count, 1)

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
