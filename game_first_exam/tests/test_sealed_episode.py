"""Sealed standard episodes, including exactly-once and cutoff behaviour."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_game_service import Backend, EnvironmentFault, Game, InvalidAction, instance
from verify_episode import verify


def seal(root):
    manifest = "".join(f"{hashlib.sha256((root / name).read_bytes()).hexdigest()}  {name}\n"
                       for name in ("final.json", "episode.jsonl"))
    (root / "episode.sha256").write_text(manifest)


def request(i, action="forward"):
    return {"expected_step": i, "request_id": str(i), "action": action}


class SealedEpisodeTests(unittest.TestCase):
    def game(self, limit=600):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        config = instance()
        config["max_steps"] = 2
        game = Game(Backend(), config, temp.name, limit)
        self.addCleanup(game.close)
        return game, Path(temp.name)

    def test_retry_rejection_and_terminal_precedence(self):
        game, path = self.game()
        with self.assertRaises(InvalidAction):
            game.submit(request(0, "illegal"))
        first = game.submit(request(0))
        self.assertEqual(game.submit(request(0)), first)
        self.assertEqual(game.steps, 1)
        last = game.submit(request(1))
        self.assertTrue(game.final["budget_exhausted"])
        self.assertEqual(game.final["reason"], "native_terminated")
        self.assertEqual(game.submit(request(1)), last)
        with self.assertRaises(ValueError):
            game.submit(request(2))
        seal(path)
        verify(path)

    def test_cutoff(self):
        for limit in (600, 1800, 3000):
            for offset in (-0.001, 0, 0.001):
                with self.subTest(limit=limit, offset=offset), patch("server.time") as clock:
                    clock.monotonic.return_value = 0
                    game, path = self.game(limit)
                    self.assertIsNone(game.started)
                    game.observe()
                    clock.monotonic.return_value = limit + offset
                    if offset < 0:
                        game.submit(request(0))
                        clock.monotonic.return_value = limit
                    with self.assertRaises(ValueError):
                        game.submit(request(game.steps))
                    self.assertEqual(game.steps, int(offset < 0))
                    self.assertEqual(game.final["reason"], "time_limit")
                    seal(path)
                    verify(path)

    def test_fault_is_not_a_low_score(self):
        game, path = self.game()
        with self.assertRaises(EnvironmentFault):
            game.submit(request(0, "crash"))
        self.assertEqual(game.final["error_category"], "environment")
        self.assertFalse(game.final["result_valid"])
        seal(path)
        verify(path)

    def test_cross_episode_and_missing_evidence(self):
        game, path = self.game()
        other, alt = self.game()
        for i in range(2):
            game.submit(request(i))
            other.submit(request(i, "noop"))
        seal(path)
        verify(path)
        trace = path / "episode.jsonl"
        original = trace.read_bytes()
        trace.write_bytes((alt / trace.name).read_bytes())
        with self.assertRaises(ValueError):
            verify(path)
        trace.write_bytes(original.replace(b"forward", b"noop"))
        with self.assertRaises(ValueError):
            verify(path)
        trace.write_bytes(original)
        final = path / "final.json"
        changed = json.loads(final.read_bytes())
        changed["metrics"]["score"] = 0
        final.write_text(json.dumps(changed))
        with self.assertRaises(ValueError):
            verify(path)
        final.write_text(json.dumps(game.final))
        seal(path)
        for name in ("episode.sha256", "episode.jsonl", "final.json"):
            file = path / name
            data = file.read_bytes()
            file.unlink()
            with self.assertRaises(FileNotFoundError):
                verify(path)
            file.write_bytes(data)

    def test_bad_accounting_even_with_matching_checksum(self):
        game, path = self.game()
        game.submit(request(0))
        game.submit(request(1))
        trace = path / "episode.jsonl"
        lines = trace.read_text().splitlines()
        for field, value in (("request_id", "0"), ("step", 3), ("reward", 3)):
            changed = dict(json.loads(lines[2]), **{field: value})
            trace.write_text("\n".join([*lines[:2], json.dumps(changed), lines[3]]) + "\n")
            seal(path)
            with self.assertRaises(ValueError):
                verify(path)


if __name__ == "__main__":
    unittest.main()
