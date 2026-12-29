import base64
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarks/untrusted"), str(ROOT / "runtime")]

from adapter import Adapter
from config_schema import register_instance_schema
from grade import grade
import instance_schema
from metric_rules import validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)


class UntrustedTest(unittest.TestCase):
    @contextmanager
    def room(self, family):
        task = ROOT / "tasks/untrusted" / f"untrusted-{family}-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as output:
            game = Game.open(Adapter, instance, None, output)
            try:
                self.assertIsNone(game.final)
                edit = "EDIT " + base64.b64encode((task / "solution/edits.json").read_bytes()).decode()
                moves = (task / "solution/moves.txt").read_text().strip()
                yield game, edit, moves
            finally:
                game.close()

    @staticmethod
    def submit(game, command):
        return game.submit({"action": command, "expected_step": game.steps, "request_id": str(game.steps)})

    def test_frozen_oracles_and_progress(self):
        for family in instance_schema.SETUPS:
            with self.subTest(family=family), self.room(family) as (game, edit, moves):
                obs = game.observe()["observation"]
                self.assertEqual(game.observe()["observation"], obs)
                self.assertTrue(all(len(row) == 50 for row in obs["board"]))
                self.assertEqual(len(obs["board"]), 25)
                self.assertIn("#START_OF_START_LEVEL#", obs["source"])
                edited = self.submit(game, edit)["observation"]
                if family != "labryinth":
                    self.assertEqual(edited["board"], obs["board"])
                scores = {0}
                for command in moves:
                    reply = self.submit(game, command)
                    scores.add(reply["observation"]["score"])
                expected = {0, 25, 50, 75, 100} if family in instance_schema.ADVANCED else {0, 33, 67, 100}
                self.assertEqual(scores, expected)
                self.assertTrue(reply["done"])
                self.assertEqual(game.final["reason"], "native_terminated")
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 100)
                self.assertTrue((game.output / "replay.mp4").is_file())
                self.assertIsNone(json.loads((game.output / "recording.json").read_text())["render_error"])
                game.final["steps"] = 2
                with self.assertRaises(ValueError):
                    grade(game.final, game.instance, validate_metrics)

    @staticmethod
    def edit(source):
        return "EDIT " + base64.b64encode(json.dumps([source]).encode()).decode()

    def test_guest_isolation_validation_and_cutoff(self):
        for code in ("while (true) {}", "const x = ;", "map.placeObject(1, 1, 'exit');",
                     "document.title = 'bad';", "map._reset();", "window.gameExam = null;"):
            with self.subTest(code=code), self.room("trapped") as (game, _, _):
                reply = self.submit(game, self.edit(code))
                self.assertTrue(reply["done"])
                self.assertTrue(game.final["metrics"]["edit_failed"])
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 0)

    def test_trapped_accepts_native_solution_outside_old_edit_template(self):
        # The old parameter interface forbade gates spanning both barriers.
        with self.room("trapped") as (game, _, _):
            command = self.edit("""
                const y = map.getPlayer().getY();
                for (const x of [1, map.getWidth() - 2]) map.placeObject(x, y, 'teleporter');
                const [a, b] = map.getDynamicObjects().slice(-2);
                a.setTarget(b);
                b.setTarget(a);
            """)
            self.submit(game, command)
            self.submit(game, "R")
            self.assertTrue(self.submit(game, "R")["observation"]["exited"])
            self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 100)

    def test_grammar_edit_lock_and_valid_incomplete_run(self):
        with self.room("robot-nav") as (game, _, _):
            with self.assertRaises(InvalidAction):
                self.submit(game, "EDIT !")
            self.assertEqual(game.steps, 0)
            self.assertEqual(self.submit(game, "W")["observation"]["command_status"], "edit_required")
            self.assertTrue(self.submit(game, self.edit("me.count = 1;"))["observation"]["edit_locked"])
            self.assertEqual(self.submit(game, self.edit(""))["observation"]["command_status"], "already_locked")
            obs = self.submit(game, "W")["observation"]
            self.assertEqual(obs["robot"], [1, 1])
            self.assertEqual(obs["robot_turns"], 1)
            game.finalize("agent_finished")
            result = grade(game.final, game.instance, validate_metrics)
            self.assertTrue(result["result_valid"])
            self.assertEqual(result["primary_score"], 0)
            game.final["metrics"]["puzzle_score"] = 100
            with self.assertRaises(ValueError):
                grade(game.final, game.instance, validate_metrics)

    def test_pointers_trap_is_a_valid_terminal_failure(self):
        with self.room("pointers") as (game, edit, _):
            self.assertNotIn("drawing", game.observe()["observation"])
            reply = self.submit(game, edit)
            self.assertTrue(reply["observation"]["drawing"])
            self.assertFalse(self.submit(game, "L")["done"])
            reply = self.submit(game, "L")
            self.assertTrue(reply["done"])
            self.assertTrue(reply["observation"]["dead"])
            self.assertFalse(reply["observation"]["exited"])
            result = grade(game.final, game.instance, validate_metrics)
            self.assertTrue(result["result_valid"])
            self.assertEqual(result["primary_score"], 0)


if __name__ == "__main__":
    unittest.main()
