"""A registered game dataset must go through the same staging as a suite."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import efe
import game_preflight
import game_selection
import prepare_games
import task_conventions as tc

ROOM = tc.task_dir("minihack-room-i01-standard")
QUEST = tc.task_dir("minihack-quest-easy-i01-standard")
PARENT = str(ROOM.parent.relative_to(ROOT))


class GameParentSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = prepare_games.load_suite_index("all")

    def test_parent_with_only_harbor_filters_stages_one_selected_exam(self):
        staged = []

        def inspect(argv, app):
            self.assertNotIn("-p", argv)
            self.assertNotIn("-i", argv)
            cfg = json.loads(Path(argv[argv.index("-c") + 1]).read_text())
            staged.extend(Path(t["path"]) for t in cfg["tasks"])
            self.assertEqual([p.name for p in staged], [ROOM.name])
            self.assertNotEqual(staged[0].resolve(), ROOM.resolve())
            self.assertTrue((staged[0] / "instruction.md").is_file())
            return 0

        with (patch("efe.load_env"), patch("efe.harbor", side_effect=inspect) as native,
              patch("efe.prepull", side_effect=AssertionError),
              patch("prepare_games.prepare_images", side_effect=AssertionError),
              patch("prepare_games.load_suite_index", return_value=self.index) as lookup,
              patch("game_preflight.validate_task", wraps=game_preflight.validate_task) as check):
            self.assertEqual(efe.run(["-p", PARENT, "-i", ROOM.name, "-a", "oracle", "--print-config"]), 0)
            lookup.assert_called_once_with("all")
            native.assert_called_once()
            check.assert_called_once()
            self.assertEqual(check.call_args.args[0]["name"], ROOM.name)
        self.assertFalse(staged[0].exists())

    def test_task_root_and_parent_keep_globs_exclusions_and_limit(self):
        with (patch("prepare_games.load_suite_index", return_value=self.index),
              patch("game_preflight.validate_task", side_effect=AssertionError),
              patch("game_exams.load_exam", side_effect=AssertionError)):
            for path in (tc.GAME_TASKS_DIR, ROOM.parent):
                args = [f"--path={path}", "--include-task-name=minihack-quest-*-i0?-standard",
                        "-x", "*-medium-*", "-l1", "--list"]
                selected = game_selection.select(args, ROOT)
                self.assertEqual([row["name"] for row in selected.rows], [QUEST.name])
                self.assertEqual(selected.args, [])
            with self.assertRaisesRegex(ValueError, "no task matches"):
                game_selection.select(["-p", PARENT, "-i", "minigrid-*"], ROOT)

    def test_explicit_suite_still_limits_parent(self):
        args = ["--game-suite", "minihack", "-p", PARENT, "--family", "room", "--standard"]
        selection = game_selection.select(args, ROOT)
        self.assertEqual([row["name"] for row in selection.rows], [ROOM.name])
        with self.assertRaisesRegex(ValueError, "no task matches"):
            game_selection.select([*args, "-i", QUEST.name], ROOT)

    def test_unpublished_task_is_reported_only_when_in_scope(self):
        # Simulate a checkout where the BALROG exams have not yet been indexed.
        smoke = prepare_games.load_suite_index("minihack")
        with patch("prepare_games.load_suite_index", return_value=smoke):
            with self.assertRaisesRegex(ValueError, "not registered.*individual task"):
                game_selection.select(["-p", PARENT, "-i", QUEST.name], ROOT)
            selected = game_selection.select(["-p", PARENT, "-i", ROOM.name], ROOT)
            self.assertEqual([row["name"] for row in selected.rows], [ROOM.name])

    def test_native_datasets_and_remote_paths_are_not_local_game_parents(self):
        with tempfile.TemporaryDirectory() as tmp, patch("prepare_games.load_suite_index", side_effect=AssertionError):
            plain = Path(tmp) / "minihack"
            (plain / ROOM.name).mkdir(parents=True)
            (plain / ROOM.name / "task.toml").write_text("[metadata]\n")
            args = ["-p", str(plain), "-i", "*room*", "-x", "*-test", "-l1", "--print-config"]
            with (patch("efe.load_env"), patch("efe.prepull", side_effect=AssertionError),
                  patch("efe.harbor", return_value=0) as native):
                self.assertEqual(efe.run(args), 0)
                native.assert_called_once_with(["run", *args], None)
            self.assertIsNone(game_selection.select(["--repo", "owner/repo", "-p", PARENT, "-i", "*"], ROOT))
            for extra in (["-p", PARENT], ["--game-suite", "minihack"], ["--list"]):
                with self.assertRaises(ValueError):
                    game_selection.select([*args, *extra], ROOT)
            with self.assertRaises(ValueError):
                game_selection.select(["-p", PARENT, "-p", str(ROOM)], ROOT)


if __name__ == "__main__":
    unittest.main()
