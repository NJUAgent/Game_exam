"""Generate a complete two-task job with real CE evidence and mutate isolated copies."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT/'game_first_exam/benchmarks/spacechem'), str(ROOT/'game_first_exam/tests')]
from report import TASKS, check_recording, read, reconcile
from game_reports import write_report
from game_runtime import report_code_metadata
from test_spacechem import Adapter, Game, grade, submit, validate_metrics


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def fixture(job):
    agent = {'name': 'oracle'}
    tasks, plans = {}, []
    for family in ('research-tutorial-1', 'bonding-5'):
        task = next(TASKS.glob(f'spacechem-{family}-*'))
        cfg = read(task/'tests/instance.json')
        record = {k: cfg[k] for k in ('benchmark', 'family', 'seed', 'metric_spec')}
        digest = (task/'DIGEST').read_text().strip()
        instruction = dict(exam_digest=digest, source='instruction.md', selected_by='default',
                           effective_sha256='fixture',
                           source_sha256=hashlib.sha256((task/'instruction.md').read_bytes()).hexdigest())
        tasks[task.name] = dict(record, digest=digest, instruction=instruction)
        trial = job/(family + '__example')
        plan = dict(task=dict(name=task.name, digest=digest, path=str(task)), agent=agent)
        plans.append(plan)
        write(trial/'lock.json', plan)
        data = trial/'artifacts/data'
        game = Game.open(Adapter, cfg, task, data, cfg['seconds'])
        try:
            if family == 'research-tutorial-1':
                submit(game, (task/'solution/design0.txt').read_text())
            game.finalize('agent_finished')
            verdict = grade(game.final, cfg, validate_metrics)
        finally:
            game.close()
        write(trial/'verifier/metrics.json', verdict)
        reward = {k: v for k, v in verdict.items() if isinstance(v, (int, float))}
        write(trial/'verifier/reward.json', reward)
        write(trial/'result.json', dict(task_name=task.name, trial_name=trial.name,
              config=dict(agent=agent, job_id='abc', trial_name=trial.name),
              verifier_result=dict(rewards=reward)))
    write(job/'lock.json', dict(trials=plans))
    write(job/'config.json', dict(job_name='example'))
    write(job/'result.json', dict(id='abc', n_total_trials=2, finished_at='done'))
    code = report_code_metadata()
    write(job/'game-provenance.json', dict(status='complete', report_code_sha256=code))
    snapshot = dict(tasks=tasks, agent='oracle', model=None, suite='example', report_code_sha256=code)
    write_report(job, snapshot, output=job/'game-report')


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.job = Path(temp.name)
        fixture(cls.job)
        cls.summary = cls.job/'game-report/summary.json'

    def reject(self, path, change):
        before = path.read_bytes()
        self.addCleanup(path.write_bytes, before)
        data = read(path)
        change(data)
        write(path, data)
        with self.assertRaises(ValueError):
            reconcile(self.job, True, read(self.summary))
        path.write_bytes(before)

    def test_original(self):
        score = reconcile(self.job, True, read(self.summary))
        self.assertEqual(score['solved'], 1)
        self.assertAlmostEqual(score['record_proximity'], 100*(45/51+1+6/11)/6)
        with self.assertRaises(ValueError):
            reconcile(self.job, False, read(self.summary))

    def test_recording(self):
        data = self.job/'research-tutorial-1__example/artifacts/data'
        check_recording(data)
        check_recording(self.job/'bonding-5__example/artifacts/data')
        for name, replacement in [('episode.jsonl', b''), ('recording.json', b'{}'),
                                  ('replay.mp4', b'incomplete')]:
            path = data/name
            before = path.read_bytes()
            try:
                path.write_bytes(replacement)
                with self.assertRaises((ValueError, OSError, RuntimeError)):
                    check_recording(data)
            finally:
                path.write_bytes(before)

    def test_summary(self):
        for field in ('record_proximity', 'sum_score', 'hypervolume_3d', 'frontier_coverage',
                      'new_frontier_points', 'runs', 'success'):
            with self.subTest(field=field):
                self.reject(self.summary, lambda x: x['trials'][1]['native_metrics'].update({field: -1}))
        self.reject(self.summary, lambda x: x['trials'][1]['native_metrics'].update(record_proximity=0))
        self.reject(self.summary, lambda x: x['trials'][1].update(primary_score=0))
        self.reject(self.summary, lambda x: x['benchmarks']['spacechem'].update(macro_primary_score=0))
        self.reject(self.summary, lambda x: x['trials'].pop())
        self.reject(self.summary, lambda x: x['trials'].__setitem__(1, x['trials'][0]))
        self.reject(self.summary, lambda x: x['trials'][1].update(trial=x['trials'][0]['trial']))
        self.reject(self.summary, lambda x: x['trials'][1].update(task=x['trials'][0]['task']))

    def test_bindings(self):
        trial = self.job/'research-tutorial-1__example'
        name = next(iter(read(self.summary)['tasks']))
        self.reject(self.summary, lambda x: x['tasks'][name]['instruction'].update(exam_digest='stale'))
        self.reject(self.job/'lock.json', lambda x: x['trials'][0]['task'].update(digest='other'))
        self.reject(trial/'lock.json', lambda x: x['task'].update(name='other'))
        self.reject(trial/'result.json', lambda x: x['config'].update(job_id='other'))
        self.reject(trial/'result.json', lambda x: x.update(trial_name='other'))
        self.reject(trial/'verifier/reward.json', lambda x: x.update(primary_score=0))
        self.reject(trial/'verifier/metrics.json', lambda x: x.update(primary_score=0))
        self.reject(trial/'artifacts/data/final.json',
                    lambda x: x['metrics']['designs'][0].update(ce='invalid'))


if __name__ == '__main__':
    unittest.main()
