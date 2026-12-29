import asyncio
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_game_service import Backend, instance

ROOT = Path(__file__).resolve().parents[2]
import game_spectator


def load_spectator(benchmark):
    spec = importlib.util.spec_from_file_location(
        f"{benchmark}_live_server", ROOT / f"game_first_exam/benchmarks/{benchmark}/live_server.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SpectatedGame


class LiveBackend(Backend):
    max_score = 2

    @property
    def info(self):
        return {"score": self.position}

    def observe(self):
        return {"feedback": f"step {self.position}"}


class SpectatorTest(unittest.TestCase):
    def test_snapshot_records_transitions_and_final(self):
        backend = LiveBackend()
        config = instance()
        with tempfile.TemporaryDirectory() as output:
            game = load_spectator("jericho")(backend, config, output, 600)
            try:
                self.check_transitions(game, Path(output) / "spectator.json")
            finally:
                game.close()

    def check_transitions(self, game, path):
        first = path.read_bytes()
        self.assertEqual(json.loads(first)["observation"]["feedback"], "step 0")
        self.assertIsNone(game.started)
        body = {"action": "forward", "expected_step": 0, "request_id": "a"}
        game.submit(body)
        next_snapshot = path.read_bytes()
        view = json.loads(next_snapshot)["observation"]
        self.assertEqual((view["step"], view["action"], view["feedback"]), (1, "forward", "step 1"))
        self.assertEqual((view["reward"], view["return"], view["score"]), (1, 1, 1))
        self.assertIsNotNone(view["frame_png_base64"])
        game.submit(body)
        with self.assertRaises(ValueError):
            game.submit({"action": "invalid", "expected_step": 1, "request_id": "b"})
        self.assertEqual(path.read_bytes(), next_snapshot)
        game.submit({"action": "forward", "expected_step": 1, "request_id": "c"})
        terminal = json.loads(path.read_bytes())
        self.assertTrue(terminal["done"])
        self.assertEqual(terminal["reason"], "native_terminated")
        self.assertEqual(terminal["final_steps"], 2)
        self.assertEqual(terminal["observation"]["step"], 2)
        events = [json.loads(line) for line in path.with_suffix(".jsonl").read_text().splitlines()]
        self.assertEqual([(e["seq"], e["kind"], e["step"]) for e in events],
                         [(0, "step", 0), (1, "step", 1), (2, "step", 2), (3, "end", 2)])
        self.assertEqual(events[2]["feedback"], "step 2")
        self.assertNotIn("frame_png_base64", events[2])

    def test_plugin_reads_only_job_sim_and_copies_terminal_artifact(self):
        async def check(job, benchmark):
            task = f"{benchmark}-long-entry-name-i01-standard"
            trial = job / f"{task[:32]}__Run"
            trial.mkdir()
            (trial / "config.json").touch()
            (trial / "lock.json").write_text(json.dumps({"task": {"name": f"embodied-first-exam/{task}"}}))
            live = {"schema": f"{benchmark}-live/1.0", "done": False}
            container = "a" * 64
            other = "b" * 64
            project = trial.name.lower() + "__env"
            chunk = b'{"seq":0}\n'
            with patch.object(game_spectator, "subprocess", wraps=game_spectator.subprocess) as process, \
                 patch.object(game_spectator, "command", side_effect=[
                f"{other}\tother__env\n{container}\t{project}",
                json.dumps(live),
            ]) as command:
                process.check_output.side_effect = [chunk + b'{"seq":', b'{"seq":1}\n']
                plugin = game_spectator.GameSpectator()
                await plugin.on_job_start(SimpleNamespace(job_dir=job))
                plugin._sample()
                command.assert_called_with(["docker", "exec", container, "cat", "/data/spectator.json"])
                target = job / "live" / f"{trial.name}.json"
                events = target.with_suffix(".jsonl")
                self.assertEqual(events.read_bytes(), chunk)
                plugin._sample_events(container, trial.name)
                self.assertEqual(process.check_output.call_args.args[0][-1], str(len(chunk)))
                self.assertEqual(events.read_bytes(), chunk + b'{"seq":1}\n')
                self.assertEqual(json.loads(target.read_bytes()), live)
                plugin._save(trial.name, json.dumps({"schema": "other-live/1.0", "done": True}))
                self.assertEqual(json.loads(target.read_bytes()), live)
                stored = trial / "artifacts/data/spectator.json"
                stored.parent.mkdir(parents=True)
                final = {**live, "done": True}
                stored.write_text(json.dumps(final))
                stored.with_suffix(".jsonl").write_bytes(chunk + b'{"seq":1}\n{"seq":2}\n')
                await plugin.on_job_end(None)
                self.assertEqual(json.loads(target.read_bytes()), final)
                self.assertEqual(events.read_bytes(), stored.with_suffix(".jsonl").read_bytes())

        with tempfile.TemporaryDirectory() as job:
            asyncio.run(check(Path(job), "jericho"))


if __name__ == "__main__":
    unittest.main()
