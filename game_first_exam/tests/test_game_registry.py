"""Exercise host metadata and discovery without starting Harbor or a game."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]

import game_registry as registry
import task_conventions as tc
from game_schemas import load_contract, load_schema, schema_paths


class BenchmarkRegistryTests(unittest.TestCase):
    def test_cutoff_notes_are_selected_by_exam_or_mode(self):
        from dataclasses import replace
        from unittest.mock import patch
        selected = replace(registry.get_benchmark('minihack'), cutoff_notes={'standard': 'session'})
        with patch.dict(registry._REGISTRY, {'minihack': selected}):
            self.assertIn('service startup', tc.render_cutoff(600, 'standard', 'MiniHack'))
        room = tc.render_cutoff(600, 'standard', 'MiniHack', 'minihack-room-i01-standard')
        self.assertIn('service startup', room)
        self.assertNotEqual(room, tc.render_cutoff(600, 'standard', 'MiniHack', 'minihack-river-i01-standard'))
        live = tc.render_cutoff(600, 'realtime', 'Crafter', 'crafter-survival-i01-realtime')
        self.assertIn('accepted action plan', live)

    def parse(self, text):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "games.toml"
            file.write_text(text)
            return registry.load_registry(file)

    def test_lookup_keeps_native_id_label_directory_and_source_distinct(self):
        item = registry.get_benchmark("babaisai")
        self.assertEqual(tc.bench_of("babaisai-example-standard"), "Baba Is AI")
        self.assertEqual(tc.BENCHMARK_IDS[item.label], item.id)
        self.assertEqual(tc.bench_dir("babaisai-example-standard"), item.task_dir)
        self.assertEqual(tc.bench_root(item.label), tc.TASKS_DIR / item.task_dir)
        self.assertEqual(tc.bench_root(item.id), tc.bench_root(item.task_dir))
        self.assertEqual(schema_paths()[item.id], item.schema)
        self.assertEqual(registry.get_benchmark_dir(item.id), item.schema.parent)
        room = "minihack-room-i01-standard"
        self.assertEqual(tc.task_dir(room), tc.TASKS_DIR / "minihack" / room)
        self.assertEqual(load_schema("minihack").BENCHMARK, "minihack")
        with self.assertRaisesRegex(ValueError, "unregistered"):
            load_schema("unknown")

    def test_metadata_only_does_not_load_schema_or_agent_packages(self):
        code = """import sys
from game_registry import list_benchmarks
assert list_benchmarks()
assert not {'harbor', 'config_schema', 'game_schemas'} & sys.modules.keys()
assert not any(name.startswith('_game_schema_') for name in sys.modules)
"""
        subprocess.run([sys.executable, "-S", "-B", "-c", code], cwd=ROOT / "scripts", check=True)

    def test_listing_and_filtered_preflight_skip_broken_sibling_schema(self):
        # Use a clean process so earlier tests cannot mask imports via load_schema's cache.
        code = """
from dataclasses import replace
from pathlib import Path
import sys
from unittest.mock import patch
import game_registry
from game_selection import select
from game_exams import MergedSuite
from game_preflight import preflight
from config_schema import _SCHEMAS

path = Path(sys.argv[1]) / 'instance_schema.py'
bad = replace(game_registry.get_benchmark('crafter'), schema=path)
with patch.dict(game_registry._REGISTRY, {'crafter': bad}):
    for source in (None, 'def broken(:'):
        if source:
            path.write_text(source)
        selection = select(['--core', '--benchmark', 'minigrid', '-l', '1', '--list'],
                           game_registry.ROOT)
        if source is None:
            assert not _SCHEMAS, _SCHEMAS
        assert len(selection.preflight()) == 1
        assert len(preflight(MergedSuite([selection.suite]), selection.rows)) == 1
        assert set(_SCHEMAS) == {'minigrid'}, _SCHEMAS
        selected_bad = select(['--core', '--benchmark', 'crafter', '-l', '1'], game_registry.ROOT)
        for check in (selected_bad.preflight, lambda: preflight(MergedSuite([selection.suite]))):
            with patch.dict(game_registry._REGISTRY, {'crafter': bad}, clear=True):
                try:
                    check()
                except ValueError as exc:
                    assert 'crafter' in str(exc) and 'schema' in str(exc), exc
                else:
                    raise AssertionError('selected or full validation accepted broken schema')
"""
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable, "-S", "-B", "-c", code, directory],
                           cwd=ROOT / "scripts", check=True)

    def test_suite_metadata_rejects_malformed_rows_without_loading_code(self):
        from config_schema import validate_suite
        from game_preflight import validate_declaration
        from prepare_games import load_suite_index
        suite = load_suite_index("minihack")
        load_schema("minihack")
        for field, invalid in (("tier", "other"), ("version", ""), ("name", None),
                               ("schema_version", "bad"), ("unexpected", True),
                               ("files_images", ["game-files"] * 2), ("files_images", ["?"]),
                               ("tasks", []), ("tasks", suite["tasks"] * 2),
                               ("tasks", [dict(suite["tasks"][0], extra=True)]),
                               ("tasks", [dict(suite["tasks"][0], name="../outside")]),
                               ("tasks", [dict(suite["tasks"][0], benchmark="unknown")])):
            bad = {**suite, field: invalid}
            for check in (validate_declaration, validate_suite):
                with self.subTest(field=field, check=check.__name__), self.assertRaises(ValueError):
                    check(bad)

    def test_defaults_explicit_paths_and_order(self):
        entries = self.parse("""
[benchmarks.room_grid]
label = "Room Grid"
contract = "scripts/benchmark_tools/client_exam.py"
schema = "game_first_exam/benchmarks/minihack/instance_schema.py"

[benchmarks.alpha]
label = "Alpha"
task_dir = "native-folder"
prefix = "example-"
contract = "scripts/benchmark_tools/client_exam.py"
schema = "game_first_exam/benchmarks/crafter/instance_schema.py"
""")
        self.assertEqual(list(entries), ["room_grid", "alpha"])
        self.assertEqual(entries["room_grid"].task_dir, "room-grid")
        self.assertEqual(entries["room_grid"].prefix, "room-grid-")
        self.assertEqual(entries["alpha"].task_dir, "native-folder")
        self.assertEqual(entries["alpha"].prefix, "example-")

    def test_alias_prefix_and_schema_collisions_are_rejected(self):
        text = """
[benchmarks.abc]
label = "First"
contract = "scripts/benchmark_tools/client_exam.py"
schema = "game_first_exam/benchmarks/minihack/instance_schema.py"

[benchmarks.def]
label = "Second"
contract = "scripts/benchmark_tools/client_exam.py"
schema = "game_first_exam/benchmarks/crafter/instance_schema.py"
"""
        for change in ('task_dir = "abc"', 'prefix = "abc-"', 'prefix = "abc-sub-"',
                       'task_dir = "first"'):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.parse(text + change)
        for left, right in (("Second", "FIRST"), ("Second", "AbC"), ("crafter", "minihack")):
            with self.subTest(change=right), self.assertRaises(ValueError):
                self.parse(text.replace(left, right))

    def test_reject_untrusted_or_malformed_registration(self):
        source = "game_first_exam/benchmarks/minihack/instance_schema.py"
        text = f'[benchmarks.minihack]\nlabel = "MiniHack"\nschema = "{source}"\ncontract = "scripts/benchmark_tools/client_exam.py"\n'
        for change in ('module = "unexpected"', 'prefix = ""', 'task_dir = "a/b"',
                       'task_dir = "../escape"', 'prefix = true', '[another_table]'):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.parse(text + change)
        for bad in ("scripts/game_registry.py", "game_first_exam/benchmarks/minihack/adapter.py",
                    source.replace("minihack/", "minihack/../minihack/"), str(ROOT / source),
                    "game_first_exam/benchmarks/missing/instance_schema.py"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.parse(text.replace(source, bad))
        helper = "scripts/benchmark_tools/client_exam.py"
        with self.assertRaisesRegex(ValueError, "registration"):
            self.parse(text.split("contract =")[0])
        for bad in ("scripts/game_registry.py", "scripts/benchmark_tools/../game_registry.py",
                    "game_first_exam/benchmarks/crafter/contract.py", str(ROOT / helper),
                    "scripts/benchmark_tools/missing.py"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "contract"):
                self.parse(text.replace(helper, bad))

    def test_incomplete_or_symlinked_contract_cannot_fall_back_to_defaults(self):
        from dataclasses import replace
        from unittest.mock import patch
        item = registry.get_benchmark("minihack")
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp).resolve() / "contract.py"
            source.write_text("def validate_instance(value, schema): pass\n")
            link = source.with_name("alias.py")
            link.symlink_to(item.contract)
            for path, error in ((source, "missing validate_layout"), (link, "invalid or missing")):
                with self.subTest(path=path), patch.dict(registry._REGISTRY, {item.id: replace(item, contract=path)}):
                    with self.assertRaisesRegex(ValueError, error):
                        load_contract(item.id)


if __name__ == "__main__":
    unittest.main()
