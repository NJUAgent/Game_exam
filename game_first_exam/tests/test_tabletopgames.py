"""Exercise frozen TAG games with Java, the native GUI and the live verifier boundary."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"),
                str(ROOT / "game_first_exam/benchmarks/tabletopgames")]
from game_schemas import register_schemas
from grade import grade
from server import InvalidAction
from tag_adapter import Adapter
from tag_metrics import validate_metrics
from tag_server import TagGame

TASKS = ROOT / "game_first_exam/tasks"
GAMES = ("sushi-go", "colt-express", "lawn-and-order")


class TabletopGamesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_schemas()

    def test_frozen_reference_episodes(self):
        for game in GAMES:
            tasks = sorted((TASKS / game).glob("*-standard"))
            self.assertEqual(len(tasks), 3)
            for task in tasks:
                with self.subTest(task=task.name):
                    instance = json.loads((task / "tests/instance.json").read_text())
                    actions = json.loads((task / "solution/actions.json").read_text())
                    adapter = Adapter(instance)
                    try:
                        self.assertEqual(adapter.fingerprint(), instance["initial_state_sha256"])
                        first = adapter.observe()
                        self.assertNotIn("results", first)
                        self.assertEqual(first["seat"], instance["seat"])
                        self.assertEqual(first["players"], instance["players"])
                        if game == "colt-express":
                            self.assertNotIn("scores", first)
                            if instance["family"] == "heist":
                                self.assertEqual(first["characters"][first["seat"]], "Ghost")
                                self.assertEqual(first["turn_type"], "NormalTurn")
                                self.assertTrue(first["hidden_turn"])
                        first["hand"].clear()
                        self.assertTrue(adapter.observe()["hand"])
                        if instance["family"] == "duel":
                            frame = adapter.frame()
                            self.assertEqual((frame.shape[-1], str(frame.dtype)), (3, "uint8"))
                            self.assertGreater(int(frame.max()), int(frame.min()))
                            self.assertEqual(adapter.fingerprint(), instance["initial_state_sha256"])
                        with self.assertRaisesRegex(ValueError, "not available"):
                            adapter.step("9999")
                        for index, action in enumerate(actions):
                            view = adapter.observe()
                            self.assertIn(action, {item["id"] for item in view["legal_actions"]})
                            if game == "colt-express":
                                self.assertIn(view["turn_type"], view["round_schedule"])
                                self.assertIn(view["round_event"], {
                                    "None", "AngryMarshall", "Braking", "PassengerRebellion", "SwivelArm",
                                    "TakeItAll", "Hostage", "PickPocket", "MarshallsRevenge"})
                                if instance["family"] == "duel" and index == 1:
                                    self.assertEqual(view["planned"], [{"card": "Shoot", "seat": 0},
                                                                      {"card": "Shoot", "seat": 1}])
                                for card in view["planned"]:
                                    if card["card"] == "hidden":
                                        self.assertEqual(card, {"card": "hidden"})
                            if game == "lawn-and-order":
                                self.assertEqual(len(view["tips"]), 2)
                            if game == "sushi-go":
                                self.assertEqual([row.count("Pudding") for row in view["tableaus"]], view["puddings"])
                            transition = adapter.step(action)
                            self.assertFalse(transition.truncated)
                            self.assertEqual(transition.terminated, index == len(actions) - 1)
                            self.assertEqual(transition.reward, int(transition.terminated))
                        self.assertTrue(adapter.success())
                        final = adapter.observe()
                        self.assertEqual(final["legal_actions"], [])
                        self.assertEqual(final["results"][instance["seat"]], "WIN_GAME")
                        self.assertNotIn("tracks", final)
                        self.assertNotIn("tiebreak", final)
                        metrics = adapter.metrics()
                        verdict = {"metrics": metrics, "return": 1, "terminated": True, "success": True}
                        validate_metrics(verdict, instance)
                        self.assertEqual(metrics["normalized_score"], 100)
                        for invalid in ({"native_results": ["WIN_GAME"] * instance["players"]},
                                        {"normalized_score": 1}, {"win": 0}):
                            with self.assertRaises(ValueError):
                                validate_metrics(dict(verdict, metrics={**metrics, **invalid}), instance)
                        if instance["family"] == "duel":
                            self.assertEqual(adapter.frame().shape, frame.shape)
                        print(f"{task.name}: native win in {len(actions)} actions, scores {final['scores']}", flush=True)
                    finally:
                        adapter.close()

    def test_rejected_and_incomplete_episodes(self):
        task = TASKS / "sushi-go/sushi-go-duel-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            game = TagGame.open(Adapter, instance, None, tmp)
            try:
                initial = game.observe()
                with self.assertRaises(InvalidAction):
                    game.submit({"action": "9999", "expected_step": 0, "request_id": "invalid"})
                self.assertEqual(game.observe()["observation"], initial["observation"])
                self.assertEqual(game.observe()["step"], 0)
                game.finalize("agent_finished")
                result = grade(game.final, instance, validate_metrics)
                self.assertEqual(result["primary_score"], 0)
                self.assertTrue(result["result_valid"])
                self.assertEqual(game.final["invalid_actions"], 1)
            finally:
                game.close()

    def test_render_failure_is_recorded_without_changing_the_grade(self):
        task = TASKS / "sushi-go/sushi-go-duel-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                Adapter, "_send", return_value={"frame": False, "error": "display failure"}):
            game = TagGame.open(Adapter, instance, None, tmp)
            game.close()
            recording = json.loads((Path(tmp) / "recording.json").read_text())
            self.assertIn("display failure", recording["render_error"])
            self.assertEqual(grade(game.final, instance, validate_metrics)["primary_score"], 0)

    def test_draw_and_qualification(self):
        metrics = dict(native_results=["DRAW_GAME", "DRAW_GAME", "LOSE_GAME"], native_scores=[30, 30, 40],
                       native_game_status="GAME_END", native_round=9, native_tick=90, native_tiebreak=None,
                       native_tracks=[[10, 10, 10], [10, 10, 10], [9, 11, 20]], win=0, normalized_score=0)
        final = {"metrics": metrics, "terminated": True, "success": False, "return": 0}
        instance = {"players": 3, "seat": 0, "benchmark": "lawn-and-order"}
        validate_metrics(final, instance)
        metrics["native_tracks"][2] = [10, 10, 20]
        with self.assertRaises(ValueError):
            validate_metrics(final, instance)
        metrics.update(native_tracks=None, native_round=3, native_tiebreak=[2, 2, 1], native_scores=[30, 30, 30])
        instance["benchmark"] = "sushi-go"
        validate_metrics(final, instance)
        metrics["native_tiebreak"][0] = 3
        with self.assertRaises(ValueError):
            validate_metrics(final, instance)


if __name__ == "__main__":
    unittest.main()
