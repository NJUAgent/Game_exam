"""Check the tournament's native cases, public views and forfeit handling."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/open_spiel"))
from league import Worker, match, official_cases
from league_game import ControllerFailure, play, start
from league_practice import EXAMPLES, examples
from league_results import replay


class OpenSpielLeagueTests(unittest.TestCase):
    def test_reply_must_be_received_before_deadline(self):
        worker = object.__new__(Worker)
        worker.received = b'"4"\n'
        with patch("league.monotonic", return_value=11):
            with self.assertRaisesRegex(ControllerFailure, "decision_timeout"):
                worker.read_line(10)

    def test_independent_replay_rejects_changed_seats_and_late_moves(self):
        case = official_cases("backgammon", 17)[0]
        pair = ["A", "B"]
        digests = ["a" * 64, "b" * 64]
        controllers = {entry: {"sha256": digest} for entry, digest in zip(pair, digests)}
        with tempfile.TemporaryDirectory() as tmp, patch("league.Worker") as worker:
            worker.return_value.move.side_effect = lambda view, deadline: view["legal_actions"][0]["id"]
            match(Path(tmp), "test", pair, case, 10, controllers)
            path = Path(tmp) / "episode.jsonl"
            result = replay(path, pair, digests, case, 10)
            self.assertEqual(result["outcome"], "native")
            self.assertEqual(sum(result["points"]), 1)
            with self.assertRaisesRegex(ValueError, "match event"):
                replay(path, pair[::-1], digests, case, 10)
            events = [json.loads(line) for line in path.read_text().splitlines()]
            next(event for event in events if event["event"] == "decision")["elapsed_s"] = 10
            path.write_text("".join(json.dumps(event) + "\n" for event in events))
            with self.assertRaisesRegex(ValueError, "timing"):
                replay(path, pair, digests, case, 10)

    def test_missing_source_forfeits_without_launching_worker(self):
        case = official_cases("oware", 12)[0]
        for digests, expected in (([None, "b" * 64], [0, 1]), ([None, None], [0, 0])):
            with tempfile.TemporaryDirectory() as tmp, patch("league.Worker") as worker:
                pair = ["A", "B"]
                controllers = {entry: {"sha256": digest} for entry, digest in zip(pair, digests)}
                match(Path(tmp), "test", pair, case, 10, controllers)
                worker.assert_not_called()
                result = replay(Path(tmp) / "episode.jsonl", pair, digests, case, 10)
                self.assertEqual(result["points"], expected)

    def test_practice_and_frozen_match_cases(self):
        for track in EXAMPLES:
            with self.subTest(track=track):
                practice = list(examples(track))
                cases = official_cases(track, 93)
                self.assertEqual(cases, official_cases(track, 93))
                self.assertEqual(len(practice), 3)
                self.assertEqual(len(cases), 3)
                for case in practice + cases:
                    game, _, _ = start(case)

                    def choose(seat, view):
                        reconstructed = game.new_initial_state()
                        for action in view["history"]:
                            reconstructed.apply_action(action)
                        self.assertEqual(reconstructed.current_player(), seat)
                        self.assertEqual(reconstructed.observation_string(seat), view["board"])
                        self.assertEqual([str(a) for a in reconstructed.legal_actions()],
                                         [a["id"] for a in view["legal_actions"]])
                        self.assertNotIn("seed", view)
                        return view["legal_actions"][0]["id"]

                    first = play(case, choose)
                    self.assertEqual(first["outcome"], "native")
                    self.assertEqual(first, play(case, choose))
                for case in cases:
                    self.assertNotIn(case["seed"], {example["seed"] for example in practice})
                    if track != "backgammon":
                        self.assertNotIn(case["opening"], [example["opening"] for example in practice])

    def test_invalid_move_and_timeout_are_seat_forfeits(self):
        case = next(examples("oware"))
        seat = start(case)[1].current_player()
        self.assertEqual(play(case, lambda *_: "illegal"),
                         {"outcome": "forfeit", "seat": seat, "reason": "illegal_action"})

        def timeout(*_):
            raise ControllerFailure("decision_timeout")

        self.assertEqual(play(case, timeout),
                         {"outcome": "forfeit", "seat": seat, "reason": "decision_timeout"})


if __name__ == "__main__":
    unittest.main()
