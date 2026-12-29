"""Exercise frozen OpenSpiel games against a direct native state."""
import copy
import json
import random
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

import pyspiel

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / name) for name in
                ("scripts", "game_first_exam/runtime", "game_first_exam/benchmarks/open_spiel")]
from game_schemas import load_schema
from grade import grade
from opponent import checker_counts, make_opponent
from server import InvalidAction
from spiel_adapter import Adapter
from spiel_metrics import validate_metrics
from spiel_server import OpenSpielGame


class OpenSpielTests(unittest.TestCase):
    def test_native_checker_encoding_and_search(self):
        state = pyspiel.load_game("backgammon").new_initial_state()
        for seat in (0, 1):
            tensor = state.observation_tensor(seat)
            for offset in (0, 96):
                self.assertEqual(sorted(n for n in checker_counts(tensor, offset) if n), [2, 3, 5, 5])
        state.apply_action(9)
        self.assertEqual(make_opponent("backgammon", {}, 8)(state), 995)

    def test_only_a_native_win_scores(self):
        for returns, terminated in (([0, 0], False), ([0, 0], True), ([-1, 1], True)):
            final = dict(terminated=terminated, success=False, metrics=dict(
                win=0, normalized_score=0, native_returns=returns))
            final["return"] = returns[0]
            validate_metrics(final, {"seat": 0})
            final["metrics"]["normalized_score"] = 100
            with self.assertRaises(ValueError):
                validate_metrics(final, {"seat": 0})

    def test_frozen_oracles_and_native_equivalence(self):
        for benchmark in ("oware", "dots-and-boxes", "backgammon"):
            load_schema(benchmark)
            tasks = sorted((ROOT / "game_first_exam/tasks" / benchmark).glob("*-standard"))
            self.assertEqual(len(tasks), 3)
            for task in tasks:
                with self.subTest(task=task.name), tempfile.TemporaryDirectory() as tmp:
                    config = tomllib.loads((task / "task.toml").read_text())
                    wall_clock = config["agent"]["timeout_sec"]
                    # Keep every difficulty tier on the same baseline budget.
                    self.assertEqual(wall_clock, 600)
                    instance = json.loads((task / "tests/instance.json").read_text())
                    native = pyspiel.load_game(instance["env_id"], instance["game_parameters"])
                    state = native.new_initial_state()
                    seat, seed = instance["seat"], instance["seed"]
                    dice = random.Random(seed)
                    opponent = make_opponent(instance["env_id"], instance["game_parameters"],
                                             instance["opponent_strength"])

                    def advance_native():
                        while not state.is_terminal() and state.current_player() != seat:
                            if state.is_chance_node():
                                moves, probs = zip(*state.chance_outcomes())
                                move = dice.choices(moves, probs)[0]
                            else:
                                move = opponent(state)
                            state.apply_action(move)

                    advance_native()
                    game = OpenSpielGame.open(Adapter, instance, None, tmp, wall_clock=wall_clock)
                    try:
                        self.assertIsNone(game.final)
                        initial = game.adapter.fingerprint()
                        self.assertEqual(initial, instance["initial_state_sha256"])
                        self.assertEqual(initial, Adapter(instance).fingerprint())
                        before = game.observe()
                        with self.assertRaises(InvalidAction):
                            game.submit({"action": "999999", "expected_step": 0, "request_id": "bad"})
                        self.assertEqual(game.invalid_actions, 1)
                        self.assertEqual(game.observe()["observation"], before["observation"])
                        self.assertEqual(game.adapter.fingerprint(), initial)
                        actions = json.loads((task / "solution/actions.json").read_text())
                        for step, action in enumerate(actions):
                            legal = state.legal_actions(seat)
                            view = game.observe()["observation"]
                            self.assertEqual(view["board"], state.observation_string(seat))
                            self.assertIsNone(view["outcome"])
                            self.assertEqual(view["legal_actions"], [
                                {"id": str(move), "label": state.action_to_string(seat, move)} for move in legal])
                            self.assertIn(int(action), legal)
                            state.apply_action(int(action))
                            advance_native()
                            request = {"action": action, "expected_step": step, "request_id": str(step)}
                            reply = game.submit(request)
                            self.assertEqual(reply, game.submit(request))
                            self.assertEqual(game.adapter.state.serialize(), state.serialize())
                            self.assertEqual(game.reward, state.player_return(seat))
                    finally:
                        game.close()
                    self.assertEqual(game.observe()["observation"]["outcome"], "win")
                    self.assertEqual(game.observe()["observation"]["legal_actions"], [])
                    self.assertTrue(state.is_terminal())
                    self.assertEqual(game.final["reason"], "native_terminated")
                    verdict = grade(game.final, instance, validate_metrics)
                    self.assertEqual(verdict["primary_score"], 100)
                    self.assertEqual(verdict["native_metrics"]["win"], 1)
                    self.assertIsNone(json.loads((Path(tmp) / "recording.json").read_text())["render_error"])
                    self.assertGreater((Path(tmp) / "replay.mp4").stat().st_size, 0)
                    tampered = copy.deepcopy(game.final)
                    tampered["metrics"]["native_returns"].reverse()
                    with self.assertRaisesRegex(ValueError, "native return"):
                        grade(tampered, instance, validate_metrics)


if __name__ == "__main__":
    unittest.main()
