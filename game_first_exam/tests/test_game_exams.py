"""Small, offline checks for suite and standalone Exam loading."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import task_conventions as tc
import files_image
import prepare_games
from game_exams import load_exam, merge_suite_rows
from game_preflight import validate_local_tasks, validate_task
from prepare_games import load_suite, load_suite_index, preflight_selection, prepare

ROOM = tc.task_dir('minihack-room-i01-standard')
PRIVILEGED = tc.task_dir('minihack-room-i01-privileged')
CRAFTER = tc.task_dir('crafter-survival-i01-realtime')
EMPTY = tc.task_dir('minigrid-empty-random-i01-standard')
COOKING = tc.task_dir('textworld-cooking-i01-standard')


class ExamTests(unittest.TestCase):
    def test_local_identity_checked_before_network_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            renamed = shutil.copytree(ROOM, Path(tmp) / 'minihack-river-i01-standard')
            with self.assertRaisesRegex(ValueError, 'task name'):
                validate_local_tasks([renamed])

    def test_refrozen_exams_reject_metadata_limits_and_collection_drift(self):
        for source, relative, before, after, error in (
            (ROOM, 'task.toml', 'family = "room"', 'family = "river"', 'metadata'),
            (ROOM, 'task.toml', 'simulator = "minihack"', 'simulator = "crafter"', 'metadata'),
            (ROOM, 'task.toml', 'timeout_sec = 600.0', 'timeout_sec = 42.0', 'limit|budget'),
            (PRIVILEGED, 'task.toml', 'cpus = 1', 'cpus = 5', 'limit|resource'),
            (ROOM, 'environment/docker-compose.yaml', 'RCB_WALL_CLOCK_S: "600"', 'RCB_WALL_CLOCK_S: "42"', 'budget'),
            (ROOM, 'environment/docker-compose.yaml', 'network_mode: none', 'network_mode: bridge', 'monitor'),
            (ROOM, 'instruction.md', 'You have 600 seconds', 'You have 42 seconds', 'budget'),
            (ROOM, 'tests/rcb_limits.json', '"agent_timeout_sec": 600', '"agent_timeout_sec": 42', 'limit'),
            (ROOM, 'task.toml', 'artifacts = [', 'artifacts = [' + tc.rcb_monitor_inject.ARTIFACT + ', ', 'artifact'),
            (CRAFTER, 'task.toml', 'python3 /opt/rcb_monitor/monitor.py seal --wait 90', 'true', 'collect'),
            (EMPTY, 'task.toml', 'kill -9 -1 2>/dev/null; exit 0', 'true', 'collect'),
            (ROOM, 'task.toml', 'kill -USR1', 'echo -USR1', 'collect'),
        ):
            with self.subTest(task=source.name, field=before), tempfile.TemporaryDirectory() as tmp:
                task = shutil.copytree(source, Path(tmp) / source.name)
                path = task / relative
                data = path.read_text()
                self.assertIn(before, data)
                path.write_text(data.replace(before, after, 1))
                (task / 'DIGEST').write_text(tc.digest(task) + '\n')
                with self.assertRaisesRegex(ValueError, error):
                    validate_local_tasks([task])

    def test_custom_benchmark_owns_its_interface_and_layout(self):
        from dataclasses import replace
        import game_registry
        from game_conditions import report_record
        from game_instances import validate_instance
        from game_schemas import load_contract

        item = game_registry.get_benchmark('minihack')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp).resolve() / 'contract.py'
            source.write_text("""
def validate_instance(value, schema):
    if value['benchmark'] != schema.BENCHMARK or value['seed'] < 0:
        raise ValueError('custom instance rejected')

def describe_interface(instance, mode):
    return dict(mode=mode, observation_profile='custom-view', action_method='schedule')

def validate_layout(exam, schema, *, images, schema_file):
    return exam.path / 'environment/sim/instance.json'
""")
            with patch.dict(game_registry._REGISTRY, {item.id: replace(item, contract=source)}):
                exam = validate_task(None, ROOM)
                self.assertEqual(exam.interface['action_method'], 'schedule')
                self.assertEqual(report_record(exam.instance, exam.mode, None)['interface'], exam.interface)
                with self.assertRaisesRegex(ValueError, 'custom instance rejected'):
                    validate_instance(dict(exam.instance, seed=-1))
                with self.assertRaises(ValueError):
                    validate_instance(dict(exam.instance, metric_spec=dict(exam.instance['metric_spec'], reducer='typo')))
                # Even an identical copy must be inside the runtime environment.
                with patch.object(load_contract(item.id), 'validate_layout', return_value=ROOM / 'tests/instance.json'):
                    with self.assertRaisesRegex(ValueError, 'runtime and verifier'):
                        validate_task(None, ROOM)

    def test_validation_and_reports_follow_the_effective_exam_interface(self):
        from types import SimpleNamespace
        from game_conditions import report_record
        from game_instructions import validate_target

        for path, protocol, method, profile in (
            (ROOM, 'game-standard/2.2', 'step', 'player-crop-9x9-v1'),
            (PRIVILEGED, 'game-actions/1.0', 'save', 'native-full-observation-v1'),
            (CRAFTER, 'game-realtime/1.0', 'submit', 'native-rgb-v1'),
        ):
            with self.subTest(path=path.name):
                exam = load_exam(path)
                exam.config['metadata']['agent_instructions'] = {'by_type': {'coding': 'instructions/test.md'}}
                variant = dict(type='coding', protocol=protocol, action_method=method,
                               observation_profile=[profile], action_mode='enum')
                who = SimpleNamespace(agent_id='test', agent_type='coding', binding={'variants': {'test': variant}})
                validate_target(exam, who)
                record = report_record(exam.instance, exam.mode, 'digest')
                self.assertEqual(record['interface'], exam.interface)
                self.assertEqual(record['observation_profile'], profile)
                self.assertEqual(exam.instance['protocol'], 'game-standard/2.2')
                if path != ROOM:
                    for key, wrong in [('protocol', exam.instance['protocol']), ('action_method', 'step'),
                                       ('observation_profile', ['other-profile'])]:
                        with self.assertRaisesRegex(ValueError, 'incompatible ' + key):
                            who.binding['variants']['test'] = {**variant, key: wrong}
                            validate_target(exam, who)

    def test_index_loads_declarations_without_opening_exams_or_images(self):
        with patch.object(tc, 'task_dir', side_effect=AssertionError('unexpected task access')), \
             patch.object(files_image, 'binding_index', side_effect=AssertionError('unexpected image access')):
            suite = load_suite_index('minihack')
        self.assertEqual(suite['tasks'][0]['name'], ROOM.name)
        with self.assertRaisesRegex(ValueError, 'distinct tasks'):
            preflight_selection(suite, [suite['tasks'][0]] * 2)
        with self.assertRaisesRegex(ValueError, 'distinct tasks'):
            preflight_selection(suite, [dict(suite['tasks'][0], family='other')])

    def test_selected_preflight_reads_only_sibling_scoring_and_selected_images(self):
        suite = load_suite_index('minihack')
        selected = suite['tasks'][:1]
        with patch('game_preflight.validate_task', wraps=validate_task) as check, \
             patch.object(files_image, 'oci', wraps=files_image.oci) as oci:
            plans = preflight_selection(suite, selected)
        self.assertEqual(list(plans), [ROOM.name])
        self.assertEqual(check.call_count, 1)
        self.assertEqual({call.args[0] for call in oci.call_args_list},
                         {'minihack-files', 'game-files', 'connection-files'})
        with tempfile.TemporaryDirectory() as tmp:
            # The unselected sibling need not have a complete task, but its score must agree.
            sibling = Path(tmp) / PRIVILEGED.name
            (sibling / 'tests').mkdir(parents=True)
            instance = load_exam(PRIVILEGED).instance
            instance['metric_spec']['success_label'] = 'other'
            (sibling / 'tests/instance.json').write_text(json.dumps(instance))
            task_dir = tc.task_dir
            with patch.object(tc, 'task_dir', side_effect=lambda n: sibling if n == sibling.name else task_dir(n)):
                with self.assertRaisesRegex(ValueError, 'incompatible metric definitions'):
                    preflight_selection(suite, selected)

    def test_merge_validates_every_source_declaration_and_image_membership(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(prepare_games, 'ROOT', Path(tmp)):
            directory = Path(tmp) / 'configs/game_suites'
            directory.mkdir(parents=True)
            original = (ROOT / 'configs/game_suites/minihack.toml').read_text()
            path = directory / 'first.toml'
            # A valid overlapping suite must not mask an invalid declaration or missing pin.
            (directory / 'second.toml').write_text(original.replace('games-minihack', 'other-minihack'))
            path.write_text(original.replace('tier = "smoke"', 'tier = "broken"'))
            with self.assertRaisesRegex(ValueError, 'first.toml.*schema/tier'):
                load_suite_index('all')
            path.write_text(original.replace('"game-files", ', ''))
            merged = load_suite_index('all')
            with self.assertRaisesRegex(ValueError, 'games-minihack.*images required'):
                preflight_selection(merged, merged['tasks'][:1])
            with self.assertRaisesRegex(ValueError, 'games-minihack.*images required'):
                load_suite('all')
            path.write_text(original)
            with patch('game_preflight.validate_task', wraps=validate_task) as check:
                suite, plans = load_suite('all')
            self.assertEqual(len(plans), len(suite['tasks']))
            self.assertEqual(check.call_count, len(plans))

    def test_prepare_can_stage_without_building_and_omits_unselected_images(self):
        suite, plans = load_suite('minihack')
        selected = suite['tasks'][:1]
        with tempfile.TemporaryDirectory() as tmp, patch('files_image.build') as build, \
             patch('prepare_games.monitor_image.ensure') as monitor, \
             patch('prepare_games.prepare_shared_sims') as shared:
            config = prepare(suite, plans, selected, Path(tmp) / 'preview.json', build_images=False)
            monitor.assert_not_called()
            build.assert_not_called()
            shared.assert_not_called()
            task = Path(json.loads(config.read_text())['tasks'][0]['path'])
            self.assertEqual(task.name, ROOM.name)
            self.assertEqual((task / 'DIGEST').read_text().strip(), tc.digest(task))
            prepare(suite, plans, selected, Path(tmp) / 'run.json')
            self.assertEqual({call.args[0] for call in build.call_args_list},
                             {'minihack-files', 'game-files', 'connection-files'})
            monitor.assert_called_once_with()
            shared.assert_called_once_with(plans, selected)

    def test_local_and_suite_paths_share_the_same_exam(self):
        paths = [ROOM, PRIVILEGED, CRAFTER, EMPTY, COOKING]
        plans = validate_local_tasks(paths)
        self.assertEqual(list(plans), [path.name for path in paths])
        for path in paths:
            with self.subTest(task=path.name):
                exam = plans[path.name]
                task, config, instance = exam
                self.assertEqual((task, config, instance), load_exam(path))
                self.assertEqual(exam.mode, tc.mode_of(path))
                self.assertEqual(exam.agent_instructions, config['metadata'].get('agent_instructions', {}))
                row = dict(name=exam.name, benchmark=exam.benchmark, family=exam.family)
                self.assertEqual(validate_task(row), exam)
                with self.assertRaisesRegex(ValueError, 'suite and instance'):
                    validate_task({**row, 'family': 'wrong'})

    def test_shared_checks_apply_across_benchmark_contracts(self):
        for source in (ROOM, EMPTY, COOKING):
            with self.subTest(task=source.name), tempfile.TemporaryDirectory() as tmp:
                task = shutil.copytree(source, Path(tmp) / source.name)
                config = task / 'task.toml'
                original = config.read_text()
                config.write_text(original.replace('network_mode = "no-network"', 'network_mode = "public"'))
                with self.assertRaisesRegex(ValueError, 'verifier isolation'):
                    validate_local_tasks([task])
                config.write_text(original)
                (task / 'DIGEST').write_text('stale')
                with self.assertRaisesRegex(ValueError, 'stale task digest'):
                    validate_local_tasks([task])

    def test_local_copy_checks_only_its_own_image_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = shutil.copytree(ROOM, Path(tmp) / ROOM.name)
            with patch.object(files_image, 'oci', wraps=files_image.oci) as oci:
                self.assertEqual(validate_local_tasks([task])[task.name].path, task.resolve())
                self.assertEqual({call.args[0] for call in oci.call_args_list},
                                 {'minihack-files', 'game-files', 'connection-files'})
            with patch.object(files_image, 'oci', return_value=(b'changed', {})):
                with self.assertRaisesRegex(ValueError, 'stale files image digest'):
                    validate_local_tasks([task])

    def test_local_rejects_duplicate_names_and_conflicting_metrics(self):
        with self.assertRaisesRegex(ValueError, 'duplicate local'):
            validate_local_tasks([ROOM, ROOM])
        with tempfile.TemporaryDirectory() as tmp:
            task = shutil.copytree(PRIVILEGED, Path(tmp) / PRIVILEGED.name)
            instance = load_exam(task).instance
            instance['metric_spec']['success_label'] = 'changed-label'
            for filename in ('tests/instance.json', 'environment/sim/instance.json'):
                (task / filename).write_text(json.dumps(instance))
            (task / 'DIGEST').write_text(tc.digest(task) + '\n')
            with self.assertRaisesRegex(ValueError, 'incompatible metric definitions'):
                validate_local_tasks([ROOM, task])

    def test_suite_merge_is_ordered_and_never_overwrites_conflicts(self):
        room = dict(name=ROOM.name, benchmark='minihack', family='room')
        grid = dict(name=EMPTY.name, benchmark='minigrid', family='empty-random')
        first = dict(name='first', tasks=[room])
        second = dict(name='second', tasks=[grid, room.copy()])
        self.assertEqual(merge_suite_rows([first, second]), [grid, room])
        second['tasks'][-1]['family'] = 'river'
        with self.assertRaisesRegex(ValueError, 'conflicting task bindings in first and second'):
            merge_suite_rows([first, second])
        with self.assertRaisesRegex(ValueError, 'duplicate task'):
            merge_suite_rows([dict(name='bad', tasks=[room, room])])


if __name__ == '__main__':
    unittest.main()
