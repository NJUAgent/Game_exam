"""Compare the pixel adapter with the pinned native engine and its verifier."""

from http.server import HTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

import numpy as np
from slimevolleygym.slimevolley import SlimeVolleyAtariEnv

GAME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GAME / "benchmarks/slimevolley"), str(GAME / "runtime"),
               str(GAME.parent / "scripts"), str(GAME.parent / "shared/connection")]
from adapter import Adapter
from agents.direct.runner import play
from game_client import GameClient
from grade import grade
from server import Game, Handler
from config_schema import register_instance_schema, validate_instance
import instance_schema
from metric_rules import validate_metrics

TASK = GAME / "tasks/slimevolley/slimevolley-pixel-vs-baseline-i01-standard"
ACTION_INDEX = {"idle": 0, "left": 1, "left_jump": 2, "jump": 3, "right_jump": 4, "right": 5}


class SlimeVolleyNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)
        cls.instance = validate_instance(json.loads((TASK / "tests/instance.json").read_text()))

    def compare(self, actions, expected_steps, expected_score, ending):
        native = SlimeVolleyAtariEnv()
        self.addCleanup(native.close)
        native.seed(self.instance["seed"])
        match = Adapter(self.instance)
        self.addCleanup(match.close)
        initial = match.fingerprint()
        self.assertEqual(initial, self.instance["initial_state_sha256"])
        np.testing.assert_array_equal(match.frame(), native.reset())
        self.assertEqual(match.frame().shape, (84, 168, 3))
        self.assertEqual(match.frame().dtype, np.uint8)
        self.assertEqual(match.observe(), match.observe())
        self.assertEqual(set(match.observe()), {"image_png_base64"})
        self.assertEqual(match.fingerprint(), initial)
        self.assertEqual(match.spec()["action_schema"]["enum"], list(ACTION_INDEX))

        game = match.env.game
        for side in ("agent_right", "agent_left"):
            np.testing.assert_array_equal(getattr(game, side).getObservation(),
                                          getattr(native.game, side).getObservation())
        total = 0
        for step, action in enumerate(actions, 1):
            expected, reward, done, info = native.step(ACTION_INDEX[action])
            result = match.step(action)
            np.testing.assert_array_equal(match.frame(), expected)
            np.testing.assert_array_equal(game.agent_right.getObservation(), info["state"])
            np.testing.assert_array_equal(game.agent_left.getObservation(), info["otherState"])
            self.assertEqual((game.agent_right.life, game.agent_left.life),
                             (info["ale.lives"], info["ale.otherLives"]))
            self.assertEqual(result.reward, reward)
            self.assertEqual(result.terminated or result.truncated, done)
            total += reward
            if done:
                break

        self.assertEqual((step, total), (expected_steps, expected_score))
        self.assertEqual((result.terminated, result.truncated), ending)
        self.assertEqual((match.metrics()["right_lives"], match.metrics()["left_lives"]),
                         (info["ale.lives"], info["ale.otherLives"]))
        final = {"steps": step, "return": total, "metrics": match.metrics(),
                 "terminated": result.terminated, "truncated": result.truncated,
                 "success": match.success()}
        validate_metrics(final, self.instance)
        self.assertEqual(match.success(), expected_score > 0)
        with self.assertRaises(ValueError):
            validate_metrics({**final, "return": total + 1}, self.instance)

    def test_direct_vlm_public_loop(self):
        # Run the unmodified image runner with deterministic replies and no model connection.
        def idle(model, messages, **kwargs):
            text, image = messages[1]["content"]
            state = json.loads(text["text"])
            self.assertEqual(set(state), {"step", "steps_remaining", "time_left_s", "actions", "previous_action"})
            self.assertEqual(state["actions"], list(ACTION_INDEX))
            self.assertIsNone(state["steps_remaining"])
            self.assertEqual(state["step"], game.steps)
            self.assertEqual(state["previous_action"], "idle" if game.steps else None)
            self.assertTrue(0 < state["time_left_s"] <= 1200)
            self.assertEqual(image["image_url"]["url"], "data:image/png;base64," +
                             game.observe()["observation"]["image_png_base64"])
            return {"text": "idle", "finish_reason": "stop"}

        with TemporaryDirectory() as root, HTTPServer(("127.0.0.1", 0), Handler) as server:
            game = server.game = Game.open(Adapter, self.instance, None, root, wall_clock=1200)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                client = GameClient(f"http://127.0.0.1:{server.server_port}")
                cfg = dict(input_mode="image", profile="native-rgb-v1", model_name="fixture",
                           instruction=(TASK / "instructions/direct_vlm.md").read_text(), timeout=30, max_tokens=16)
                play(client, cfg, Path(root), decide=idle)
                self.assertTrue(client.observe()["done"])
                self.assertEqual(len(list((Path(root) / "screens").glob("*.png"))), 557)
                score = grade(game.final, self.instance, validate_metrics)
                self.assertEqual((score["steps"], score["return"], score["success"]), (557, -5, 0))
            finally:
                server.shutdown()
                thread.join()
                game.close()

    def test_end_flags_and_score_boundaries(self):
        for steps, right, left, win in [(0, 5, 5, False), (500, 5, 4, False), (3000, 3, 3, False),
                                        (3000, 1, 0, True), (3000, 0, 1, False)]:
            with self.subTest(steps=steps, right=right, left=left):
                metrics = dict(right_lives=right, left_lives=left, native_steps=steps,
                               points_for=5 - left, points_against=5 - right, native_return=right - left)
                terminated = min(left, right) == 0
                final = {"steps": steps, "return": right - left, "metrics": metrics, "success": win,
                         "terminated": terminated, "truncated": steps == 3000 and not terminated}
                validate_metrics(final, self.instance)
                with self.assertRaises(ValueError):
                    validate_metrics({**final, "success": not win}, self.instance)

    def test_reference_matches_native_to_frame_limit(self):
        actions = json.loads((TASK / "solution/actions.json").read_text())
        self.compare(actions, 3000, 1, (False, True))

    def test_idle_matches_native_to_life_exhaustion(self):
        self.compare(["idle"] * 3000, 557, -5, (True, False))

    def test_each_discrete_action_matches_native(self):
        for action, index in ACTION_INDEX.items():
            with self.subTest(action=action):
                native = SlimeVolleyAtariEnv()
                match = Adapter(self.instance)
                try:
                    native.seed(self.instance["seed"])
                    native.reset()
                    expected, reward, _, _ = native.step(index)
                    result = match.step(action)
                    np.testing.assert_array_equal(match.frame(), expected)
                    self.assertEqual(result.reward, reward)
                finally:
                    native.close()
                    match.close()


if __name__ == "__main__":
    unittest.main()
