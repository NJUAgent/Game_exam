"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/textcraft"
sys.path[:0] = [str(EXAM / "benchmarks/textcraft"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter, EntityIds
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler
import textcraft
from textcraft.agents.scripted import make_scripted_agent
from textcraft.engine import entities, map as terrain
from textcraft.engine.game import initialize_game
from textcraft.rendering.state_renderer import render_state

register_instance_schema(instance_schema)


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def play(task, orders, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = GameClient(f"http://127.0.0.1:{server.server_port}", startup_timeout=3)
            state = client.observe()
            for action in orders.read_text().splitlines():
                if state["done"]:
                    break
                state = client.step(action, state["step"])
        finally:
            server.shutdown()
            worker.join()
            game.close()
    final = json.loads((output / "final.json").read_text())
    result = grade(final, config, validate_metrics)
    return final, result


class TextCraftTests(unittest.TestCase):
    def setUp(self):
        self.task = TASKS / "textcraft-rush-i02-standard"

    def test_observation_and_frame_are_read_only(self):
        config = load(self.task)
        a = Adapter(config)
        self.assertEqual(a.fingerprint(), config["initial_state_sha256"])
        self.assertEqual(a.observe()["text"], render_state(a.state, 1))
        self.assertNotIn(a.state.players[1].structures[0].id, a.observe()["text"])
        self.assertIn("harvest", a.spec()["rules"])
        self.assertEqual(a.frame().shape, (576, 896, 3))
        self.assertEqual(a.fingerprint(), config["initial_state_sha256"])

    def test_native_equivalence(self):
        config = load(self.task)
        game = Adapter(config)
        seed = config["seed"]
        ids = EntityIds(seed)
        arena = Path(textcraft.__file__).parent / "maps/pool/bottleneck_2p.json"
        with patch.object(terrain, "uuid", ids), patch.object(entities, "uuid", ids):
            native = initialize_game(json.loads(arena.read_text()), seed=seed)
        bot = make_scripted_agent("rush", seed=seed)
        for action in (self.task / "solution/orders.jsonl").read_text().splitlines()[:12]:
            game.step(action)
            with patch.object(entities, "uuid", ids):
                native.tick(json.loads(action), bot.get_orders(native.state, 2))
            self.assertEqual(game.state.model_dump(), native.state.model_dump())
            self.assertEqual(game.observe()["text"], render_state(native.state, 1))

    def test_tick_limit_draw(self):
        config = load(self.task)
        game = Adapter(config)
        game.state.tick = config["max_steps"] - 1
        self.assertTrue(game.step("[]").terminated)
        self.assertIsNone(game.metrics()["winner"])
        self.assertFalse(game.success())

    def test_bad_config(self):
        for field, value in [("opponent", "other"), ("env_id", "unknown"), ("max_steps", 20)]:
            with self.assertRaises(ValueError):
                validate_instance({**load(self.task), field: value})

    def test_malformed_and_surrender(self):
        game = Adapter(load(self.task))
        self.assertFalse(game.step("[bad]").terminated)
        self.assertTrue(game.observe()["malformed_orders"])
        self.assertTrue(game.step('[{"action":"surrender"}]').terminated)
        self.assertEqual(game.metrics()["winner"], 2)
        self.assertFalse(game.success())

    def test_replays(self):
        for task in sorted(TASKS.glob("textcraft-*-standard")):
            self.check_replay(task, task / "solution/orders.jsonl", 1)
        self.check_replay(self.task, EXAM / "tests/benchmarks/textcraft/loss.jsonl", 2)

    def check_replay(self, task, orders, winner):
        with self.subTest(task=task.name, winner=winner), tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            final, result = play(task, orders, folder)
            self.assertEqual(final["reason"], "native_terminated")
            self.assertEqual(final["metrics"]["winner"], winner)
            self.assertEqual(result["primary_score"], int(winner == 1))
            self.assertEqual(final["steps"], len(orders.read_text().splitlines()))
            self.assertIsNone(json.loads((folder / "recording.json").read_text())["render_error"])
            self.assertGreater((folder / "replay.mp4").stat().st_size, 0)
            final["metrics"]["win"] = int(winner != 1)
            with self.assertRaises(ValueError):
                grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
