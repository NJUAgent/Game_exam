"""The public checkout contains games and their shared dependencies only."""
import sys
import json
import runpy
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'ci_checks')]
import files_image
import task_conventions as tc


class ProtocolPathTests(unittest.TestCase):
    def setUp(self):
        self.scan = runpy.run_path(str(ROOT / "ci_checks/check-protocol.py"))

    def flagged(self, path, data):
        hits = self.scan["hits"]
        hits.clear()
        self.scan["check_paths"](path, data)
        return bool(hits)

    def test_only_declared_sim_sources_are_container_paths(self):
        path = "game_first_exam/tasks/example/example-i01-standard/task.toml"
        for name in ("judge", "native", "runtime-diagnostics"):
            source = f"/data/{name}/".encode()
            item = b'{ source = "' + source + b'", service = "sim" },'
            valid = b"artifacts = [\n  " + item + b"\n]\n"
            self.assertFalse(self.flagged(path, valid))
            for unsafe in (valid.replace(b'"sim"', b'"main"'), valid.replace(b"artifacts", b"other"),
                           valid.replace(b"source", b"destination"), valid.replace(source, source+b"../"),
                           valid + b'host = "' + source + b'"', valid + b"# " + item,
                           valid + b"other = [\n" + item + b"\n]\n"):
                self.assertTrue(self.flagged(path, unsafe), unsafe)
            self.assertTrue(self.flagged("notes.md", valid))

    def test_personal_path_in_new_sources_or_documentation_is_rejected(self):
        for home in ("Users", "home"):
            for path in ("README.md", "game_first_exam/benchmarks/new/native/test.c"):
                self.assertTrue(self.flagged(path, f"/{home}/example/story.z5".encode()))


class LayoutTests(unittest.TestCase):
    def test_game_task_discovery_without_robot_sources(self):
        for benchmark, name in (
            ('MiniHack', 'minihack-room-i01-standard'),
            ('Crafter', 'crafter-survival-i01-realtime'),
        ):
            with self.subTest(benchmark=benchmark):
                task = tc.task_dir(name)
                self.assertTrue((task / 'task.toml').is_file())
                self.assertIn(task, tc.iter_tasks())
                self.assertEqual(task.parent, tc.bench_root(benchmark))
                self.assertEqual(ROOT / tc.task_relpath(name), task)
        self.assertTrue(tc.task_dir('minihack-room-i01-standard').is_relative_to(ROOT / 'game_first_exam/tasks'))
        self.assertFalse((ROOT / 'embodied_first_exam').exists())
        self.assertFalse((ROOT / 'tasks').exists())
        self.assertFalse((ROOT / 'website').exists())
        self.assertEqual(len(tc.iter_tasks()), len(set(tc.iter_tasks())))
        self.assertEqual(tc.check_layout(), [])

    def test_explicit_external_task_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / 'minihack/minihack-room-i01-standard'
            task.mkdir(parents=True)
            (task / 'task.toml').write_text('')
            self.assertEqual(tc.task_dir(task.name, root), task)
            self.assertEqual(tc.iter_tasks(root), [task])

    def test_large_native_catalog_requires_exact_task_index(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tc, 'FOLDER_MAX', 3):
            root=Path(tmp);folder=root/'minihack';folder.mkdir()
            names=[f'minihack-example{i}-i01-standard' for i in range(4)]
            for name in names:
                task=folder/name;task.mkdir();(task/'task.toml').write_text('')
            self.assertTrue(tc.check_layout(root))
            index=folder/'TASK_INDEX.json'
            index.write_text(json.dumps(dict(schema_version='game-task-index/1.0',tasks=names)))
            self.assertEqual(tc.check_layout(root),[])
            for wrong in [names[:-1], names+[names[-1]], names+['../outside']]:
                index.write_text(json.dumps(dict(schema_version='game-task-index/1.0',tasks=wrong)))
                self.assertTrue(tc.check_layout(root))
            index.write_text('{invalid')
            self.assertTrue(tc.check_layout(root))

    def test_game_and_shared_images_resolve_without_duplicates(self):
        manifests = files_image.manifests()
        self.assertEqual(len({path.parent.name for path in manifests}), len(manifests))
        for name, parent in [('game-files', 'game_first_exam/images'), ('connection-files', 'images'), ('monitor', 'images')]:
            self.assertEqual(files_image.image_dir(name), ROOT / parent / name)
        self.assertIn(files_image.image_dir('game-files') / 'FILES.json', manifests)


if __name__ == '__main__':
    unittest.main()
