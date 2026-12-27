"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

from collections import deque
import json
import subprocess
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/tankmaze"
sys.path[:0] = [str(EXAM / "benchmarks/tankmaze"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import EXPANSION, EXTRA_MAPS, schedule, score_share, validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "tankmaze-debut-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def play(task, script, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = GameClient(f"http://127.0.0.1:{server.server_port}", startup_timeout=3)
            with patch("game_client.GameClient", return_value=client):
                runpy.run_path(str(script), run_name="__main__")
        finally:
            server.shutdown()
            worker.join()
            game.close()
    return json.loads((output / "final.json").read_text())


class NativeTests(unittest.TestCase):
    def test_schedule(self):
        fixtures = list(schedule(42).values())
        self.assertEqual(len(fixtures), 12)
        self.assertEqual([layout for _, layout, _ in fixtures],
                         [2, 1, 3, 0, 3, 2, 0, 1, 1, 3, 2, 0])
        self.assertEqual({(m, a) for m, a, _ in fixtures},
                         {(mode, layout) for mode in range(3) for layout in range(4)})

    def test_expansion_draw(self):
        self.assertEqual(len(EXPANSION), 12)
        self.assertEqual({(m, a) for m, a, _ in EXPANSION.values()},
                         {(m, a) for m in range(3) for a in range(4, 8)})
        self.assertFalse(EXPANSION.keys() & schedule(42).keys())
        for family, (_, _, seed) in EXPANSION.items():
            config = load(TASKS / f"tankmaze-{family}-i01-standard")
            self.assertEqual(config["seed"], seed)
            validate_instance(config)
            with self.assertRaises(ValueError):
                validate_instance(dict(config, seed=42))

    def test_expansion_maps(self):
        maps = json.loads((EXAM / "benchmarks/tankmaze/arenas.json").read_text())
        self.assertEqual(tuple(m["name"] for m in maps), EXTRA_MAPS)
        self.assertEqual(len({tuple(m["rows"]) for m in maps}), 4)
        for arena in maps:
            with self.subTest(maze=arena["name"]):
                grid = arena["rows"]
                self.assertEqual(len(grid), 13)
                self.assertTrue(all(len(row) == 21 and row[0] == row[-1] == "#" for row in grid))
                self.assertEqual(grid[0], "#" * 21)
                cells = "".join(grid)
                self.assertFalse(set(cells) - set("#.*12"))
                self.assertEqual(cells, cells[::-1].translate(str.maketrans("12", "21")))
                self.assertEqual(cells.count("1"), 1)
                self.assertEqual(cells.count("2"), 1)

                # Require a route that also avoids cells immediately beside a mine.
                start, goal = cells.index("1"), cells.index("2")
                unsafe = {i + d for i, cell in enumerate(cells) if cell == "*"
                          for d in (0, -1, 1, -21, 21)}
                self.assertNotIn(start, unsafe)
                queue = deque([start])
                visited = {start}
                while queue:
                    pos = queue.popleft()
                    for nxt in (pos - 1, pos + 1, pos - 21, pos + 21):
                        if cells[nxt] != "#" and nxt not in visited and nxt not in unsafe:
                            visited.add(nxt)
                            queue.append(nxt)
                self.assertIn(goal, visited)

    def test_score_share(self):
        for own, opponent, finished, expected in [
            (0, 0, True, 0), (0, 10, True, 0), (10, 0, True, 1),
            (10, 5, True, 2/3), (5, 10, True, 1/3), (3, 3, True, .5),
            (1, 0, True, 1), (1, 0, False, .1), (6, 8, False, 6/14),
        ]:
            with self.subTest(own=own, opponent=opponent, finished=finished):
                state = {"points": own, "against": opponent, "ended": finished}
                self.assertEqual(score_share(state), expected)

    def test_partial_score_and_tampering(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        total = 0
        for action in json.loads((CONTROL / "solution/route.json").read_text()):
            transition = game.step(action)
            total += transition.reward
            if game.metrics()["points"]:
                break
        self.assertEqual(total, 0.1)
        self.assertFalse(game.success())
        evidence = {"metrics": game.metrics(), "steps": game.steps, "return": total,
                    "success": False, "terminated": False, "truncated": False}
        validate_metrics(evidence, config)
        for key, value in (("score_share", 1), ("ended", True), ("clock", -1), ("points", 2)):
            altered = dict(evidence, metrics={**evidence["metrics"], key: value})
            with self.assertRaises(ValueError):
                validate_metrics(altered, config)

    def test_opening(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        game.spec()
        game.observe()
        self.assertEqual(game.frame().shape[2], 3)
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        config["seed"] += 1
        with self.assertRaises(ValueError):
            validate_instance(config)

    def test_maze(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.observe()["grid"].clear()
        self.assertEqual(len(game.observe()["grid"]), 13)
        game.step("W")
        self.assertLess(game.observe()["clock"], 120)
        self.assertEqual(len(game.observe()["players"]), 2)

    def test_expired_session_cannot_win(self):
        task = sorted(TASKS.glob("*-standard"))[-1]
        with tempfile.TemporaryDirectory() as directory:
            config = load(task)
            game = Game.open(Adapter, config, None, Path(directory), wall_clock=1)
            try:
                game.observe()
                game.started -= 2
                self.assertTrue(game.observe()["done"])
                self.assertEqual(game.final["reason"], "time_limit")
                verdict = grade(game.final, config, validate_metrics)
                self.assertTrue(verdict["result_valid"])
                self.assertEqual(verdict["primary_score"], 0)
            finally:
                game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 24)
        for task in (CONTROL, TASKS / "tankmaze-slalom-rookie-i01-standard"):
            cases.append((task, EXAM / "tests/benchmarks/tankmaze/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                wrong_map = "CROSSROADS" if final["metrics"]["family"] in EXPANSION else "SLALOM"
                tampered = dict(final, metrics=dict(final["metrics"], maze=wrong_map))
                with self.assertRaises(ValueError):
                    grade(tampered, load(task), validate_metrics)
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
