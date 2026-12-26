"""Capture actual runtime image identity without collecting container secrets."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from game_runtime import (
    RuntimeCapture,
    frozen_instance_metadata,
    git_metadata,
    project_trial,
    report_code_metadata,
    report_scope,
    validate_report_code,
)


class RuntimeTests(unittest.TestCase):
    def frozen_task(self, root, services):
        task = root / 'frozen-task'
        (task / 'environment').mkdir(parents=True)
        (task / 'environment/docker-compose.yaml').write_text(
            'services:\n' + ''.join(f'  {service}:\n    image: fixture:local\n' for service in services))
        return task

    def test_historical_results_cannot_silently_use_changed_scoring_code(self):
        snapshot = {'report_code_sha256': report_code_metadata()}
        validate_report_code(snapshot)
        snapshot['report_code_sha256']['game_first_exam/runtime/reducers.py'] = 'changed'
        with self.assertRaises(ValueError): validate_report_code(snapshot)
        with self.assertRaises(ValueError): validate_report_code({})

    def test_indirect_classification_dependencies_are_frozen(self):
        from game_registry import ROOT, list_benchmarks
        snapshot = {'report_code_sha256': report_code_metadata()}
        contracts = {b.contract.relative_to(ROOT).as_posix() for b in list_benchmarks()}
        for name in ('scripts/account_failure_check.py', 'scripts/retry_policy.py',
                     'scripts/game_evidence.py', 'scripts/game_conditions.py', 'configs/game_reporting.toml',
                     'scripts/game_registry.py', 'scripts/game_exams.py', 'scripts/game_instructions.py',
                     'scripts/game_agent_config.py', 'configs/game_benchmarks.toml', 'configs/game_agents.toml',
                     'scripts/game_selection.py', 'scripts/game_job_guard.py', 'scripts/game_run_status.py',
                     'scripts/game_runtime.py', 'game_first_exam/runtime/config_schema.py', *sorted(contracts)):
            with self.subTest(name=name):
                self.assertIn(name, snapshot['report_code_sha256'])
                changed = {**snapshot['report_code_sha256'], name: 'changed'}
                with patch('game_runtime.report_code_metadata', return_value=changed), self.assertRaises(ValueError):
                    validate_report_code(snapshot)

    def test_report_pins_only_the_used_schemas_contracts_and_config_entries(self):
        from game_registry import ROOT
        scope = report_scope(['minihack'], 'oracle')
        frozen = report_code_metadata(scope)
        schema = 'game_first_exam/benchmarks/minihack/instance_schema.py'
        self.assertIn(schema, frozen)
        self.assertIn('scripts/benchmark_tools/client_exam.py', frozen)
        self.assertIn('scripts/account_failure_check.py', frozen)
        other = 'game_first_exam/benchmarks/crafter/instance_schema.py'
        self.assertNotIn(other, frozen)
        self.assertNotIn('scripts/benchmark_tools/collected_files.py', frozen)
        both = report_code_metadata(report_scope(['minihack', 'crafter'], 'oracle'))
        self.assertIn(other, both)
        self.assertIn(schema, both)
        original = Path.read_bytes
        for filename, unrelated, related in (
            ('configs/game_reporting.toml', b'\n[elsewhere]\ngroup_by=[]\n', b'\n[minihack]\ngroup_by=[]\n'),
            ('configs/game_agents.toml', b'\n[agents.extra]\ntype="coding"\n', b'\n[agents.oracle]\ntype="coding"\n'),
            ('configs/game_benchmarks.toml', b'\n[benchmarks.other]\nlabel="Other"\n',
             b'\n[benchmarks.minihack.experimental]\nflag=1\n'),
            (schema, b'', b'\n# changed validation\n'),
        ):
            for suffix, same in ((unrelated, True), (related, False)):
                def read(path):
                    return original(path) + (suffix if path == ROOT / filename else b'')
                with self.subTest(file=filename, same=same), patch.object(Path, 'read_bytes', read):
                    self.assertEqual(report_code_metadata(scope) == frozen, same)

    def test_git_short_circuits_and_records_unknown_on_failure(self):
        root = Path.cwd()
        head = 'a' * 40
        diff = subprocess.CompletedProcess(['git'], 1)
        with patch('game_runtime.command', return_value=f'{root}\n{head}') as cmd, \
             patch('game_runtime.subprocess.run', return_value=diff) as run:
            self.assertIs(git_metadata(root)['git_dirty'], True)
            self.assertEqual((cmd.call_count, run.call_count), (1, 1))
        with patch('game_runtime.command', return_value=f'{root}\n{head}'), \
             patch('game_runtime.subprocess.run', side_effect=subprocess.TimeoutExpired('git', 10)):
            self.assertEqual(git_metadata(root), dict(git_commit=head, git_dirty=None, git_status='timeout'))
        with patch('game_runtime.command', side_effect=FileNotFoundError):
            self.assertEqual(git_metadata(root), dict(git_commit=None, git_dirty=None, git_status='unavailable'))

    def test_complete_instance_is_frozen_and_detached(self):
        import hashlib
        instance = {'engine_commit': 'abc', 'native_max_steps': 100, 'future_field': {'values': [1]}}
        record = frozen_instance_metadata(instance)
        instance['future_field']['values'].append(2)
        self.assertEqual(record['instance']['future_field']['values'], [1])
        encoded = json.dumps(record['instance'], sort_keys=True, separators=(',', ':')).encode()
        self.assertEqual(record['instance_sha256'], hashlib.sha256(encoded).hexdigest())

    def test_project_selection_does_not_capture_other_jobs(self):
        self.assertEqual(project_trial('a__xyz__env', ['A__xYz']), 'A__xYz')
        self.assertEqual(project_trial('a__xyz__verifier__trial', ['A__xYz']), 'A__xYz')
        self.assertIsNone(project_trial('a__xyz-other__env', ['A__xYz']))
        self.assertIsNone(project_trial('another__env', ['A__xYz']))

    def test_privileged_coverage_has_no_sim_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            job=Path(tmp);trial=job/'room__abc';trial.mkdir()
            (trial/'config.json').write_text('{}')
            task = self.frozen_task(job, ('main', 'rcb_monitor'))
            (trial/'lock.json').write_text(json.dumps({'task':{'name':'minihack-room-i01-privileged','path':str(task)}}))
            capture=RuntimeCapture(job)
            for i,(project,service) in enumerate([('room__abc__env','main'),('room__abc__env','rcb_monitor'),('room__abc__verifier__trial','main')]):
                capture.records[str(i)]={'trial':trial.name,'project':project,'service':service}
            capture.stop.set();capture.thread.start();capture.thread.join()
            self.assertTrue(capture.finish()['complete'])

    def test_submission_standard_coverage_does_not_require_sim(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); trial = job / 'submission__abc'; trial.mkdir()
            (trial / 'config.json').write_text('{}')
            task = self.frozen_task(job, ('main', 'rcb_monitor'))
            (trial / 'lock.json').write_text(json.dumps({'task': {'name': 'duel-standard', 'path': str(task)}}))
            capture = RuntimeCapture(job)
            for i, (project, service) in enumerate([
                ('submission__abc__env', 'main'), ('submission__abc__env', 'rcb_monitor'),
                ('submission__abc__verifier__trial', 'main')]):
                capture.records[str(i)] = {'trial': trial.name, 'project': project, 'service': service}
            capture.stop.set(); capture.thread.start(); capture.thread.join()
            self.assertTrue(capture.finish()['complete'])

    def test_declared_extra_service_must_be_captured(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); trial = job / 'game__abc'; trial.mkdir()
            (trial / 'config.json').write_text('{}')
            task = self.frozen_task(job, ('main', 'sim', 'rcb_monitor', 'controller'))
            (trial / 'lock.json').write_text(json.dumps({'task': {'path': str(task)}}))
            capture = RuntimeCapture(job)
            for i, (project, service) in enumerate([
                ('game__abc__env', 'main'), ('game__abc__env', 'sim'),
                ('game__abc__env', 'rcb_monitor'), ('game__abc__verifier__trial', 'main')]):
                capture.records[str(i)] = {'trial': trial.name, 'project': project, 'service': service}
            capture.stop.set(); capture.thread.start(); capture.thread.join()
            self.assertFalse(capture.finish()['complete'])
            saved = json.loads((job / 'runtime-images.json').read_text())
            self.assertEqual(saved['coverage'][trial.name]['missing_roles'], [['game__abc__env', 'controller']])

    def test_missing_frozen_services_cannot_claim_complete_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); trial = job / 'game__abc'; trial.mkdir()
            (trial / 'config.json').write_text('{}')
            capture = RuntimeCapture(job)
            for i, (project, service) in enumerate([
                ('game__abc__env', 'main'), ('game__abc__env', 'sim'),
                ('game__abc__env', 'rcb_monitor'), ('game__abc__verifier__trial', 'main')]):
                capture.records[str(i)] = {'trial': trial.name, 'project': project, 'service': service}
            capture.stop.set(); capture.thread.start(); capture.thread.join()
            self.assertFalse(capture.finish()['complete'])
            saved = json.loads((job / 'runtime-images.json').read_text())
            self.assertIn('configuration_error', saved['coverage'][trial.name])

    def test_debug_containers_with_inherited_compose_labels_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); trial = job/'task__ABC'; trial.mkdir(); (trial/'config.json').write_text('{}')
            capture = RuntimeCapture(job)
            labels = 'com.docker.compose.project=task__abc__verifier__trial,com.docker.compose.service=main'
            rows = [{'ID': 'real', 'Names': 'task__abc__verifier__trial-main-1', 'Labels': labels},
                    {'ID': 'debug', 'Names': 'independent_read_only_probe', 'Labels': labels}]
            calls = []
            def fake(argv):
                calls.append(argv)
                if argv[1] == 'ps': return '\n'.join(json.dumps(x) for x in rows)
                if argv[1] == 'inspect':
                    self.assertEqual(argv[-1], 'real')
                    return json.dumps(['real', 'sha256:actual', 'frozen-runtime', 1024, 1000000000, 128])
                if argv[1:3] == ['image', 'inspect']: return json.dumps([[], 'linux', 'arm64'])
                raise AssertionError(argv)
            with patch('game_runtime.command', fake): capture.sample()
            self.assertEqual(set(capture.records), {'real'})
            self.assertEqual(capture.records['real']['container_name'], rows[0]['Names'])
            self.assertFalse(any('debug' in x for argv in calls for x in argv))

    def test_actual_image_hash_and_caps_are_captured_but_env_is_never_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); trial = job / 'task__ABC'; trial.mkdir(); (trial / 'config.json').write_text('{}')
            task = self.frozen_task(job, ('main', 'sim', 'rcb_monitor'))
            (trial / 'lock.json').write_text(json.dumps({'task': {'path': str(task)}}))
            capture = RuntimeCapture(job)
            calls = []
            def fake(argv):
                calls.append(argv)
                if argv[1] == 'ps':
                    return json.dumps({'ID': 'id', 'Names': 'task__abc__env-sim-1', 'Labels': 'com.docker.compose.project=task__abc__env,com.docker.compose.service=sim'})
                if argv[1] == 'inspect': return json.dumps(['id', 'sha256:actual', 'local-tag', 1024, 1000000000, 128])
                if argv[1:3] == ['image', 'inspect']: return json.dumps([[], 'linux', 'arm64'])
                raise AssertionError(argv)
            with patch('game_runtime.command', fake): capture.sample()
            data = capture.records['id']
            self.assertEqual(data['image_id'], 'sha256:actual')
            self.assertEqual(data['architecture'], 'arm64')
            self.assertEqual(data['memory_bytes'], 1024)
            self.assertFalse(any('.Config.Env' in str(c) for c in calls))
            self.assertEqual(set(data), {'trial','project','service','container_id','image_id','configured_image',
                'repo_digests','os','architecture','memory_bytes','nano_cpus','pids_limit','container_name'})
            # Missing short-lived containers are disclosed, not inferred from a tag.
            capture.stop.set(); capture.thread.start(); capture.thread.join()
            result = capture.finish()
            self.assertFalse(result['complete'])
            saved = json.loads((job / 'runtime-images.json').read_text())
            self.assertEqual(len(saved['coverage']['task__ABC']['missing_roles']), 3)


if __name__ == '__main__':
    unittest.main()
