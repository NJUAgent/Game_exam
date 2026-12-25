"""Reconcile a complete SpaceChem Harbor job with sealed designs before scoring."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'game_first_exam/runtime')]
from game_reports import aggregate, summarize_trial
from game_runtime import RUNNER_VERSION, validate_report_code
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from task_conventions import digest

TASKS = ROOT / 'game_first_exam/tasks/spacechem'
# Exact task-name/digest sets from f41b000. Only the agent Dockerfile changed.
PRE_CACHE_FIX = {
    'spacechem': 'dc2bf6beaa6b4e7db07b823fbd30064101294ee4134816cbea57bae93ff3154f',
    'spacechem-smoke': 'b9c753ff735ac4fec694984484092cbd1303fea88d685d575b665457aae16f46',
}


def read(path):
    return json.loads(path.read_text())


def same(actual, expected, label):
    # Preserve JSON types (in particular false vs 0), rejecting non-finite scores.
    if json.dumps(actual, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True, allow_nan=False):
        raise ValueError(f'{label}: evidence mismatch')


def task_set(digests):
    data = ''.join(f'{k} {v}\n' for k, v in sorted(digests.items()))
    return hashlib.sha256(data.encode()).hexdigest()


def check_trial(path, plan, job_id, config):
    name = plan['task']['name']
    same(read(path/'lock.json'), plan, name + ' trial lock')
    result = read(path/'result.json')
    same(result['task_name'].rsplit('/', 1)[-1], name, name + ' task')
    same(result['trial_name'], path.name, name + ' trial')
    same(result['config']['trial_name'], path.name, name + ' configured trial')
    same(result['config']['job_id'], job_id, name + ' job')
    for key in ('name', 'model_name'):
        same(result['config']['agent'].get(key), plan['agent'].get(key), name + ' agent ' + key)
    if (result.get('exception_info') or {}).get('exception_type') not in (None, 'AgentTimeoutError'):
        raise ValueError(f'{name}: invalid trial exception')

    # The shared grader checks the terminal state. validate_metrics replays the CE
    # designs and recalculates all metrics using the local frozen archive.
    verdict = grade(read(path/'artifacts/data/final.json'), config, validate_metrics)
    if not verdict['result_valid'] or verdict['infra_error']:
        raise ValueError(f'{name}: invalid sealed result')
    same(read(path/'verifier/metrics.json'), verdict, name + ' verifier metrics')
    rewards = read(path/'verifier/reward.json')
    if rewards != result['verifier_result']['rewards']:
        raise ValueError(f'{name}: Harbor rewards differ from verifier')
    for key in ('primary_score', 'return', 'success', 'steps', 'result_valid', 'infra_error',
                'sim_error', 'environment_error', 'graded_by_live'):
        same(rewards[key], verdict[key], name + ' reward ' + key)

    row = summarize_trial(path/'result.json')
    if not row['valid']:
        raise ValueError(f'{name}: invalid Harbor result')
    row['native_metrics'] = verdict['native_metrics']
    return row


def summarize(job, smoke=False):
    load_schema('spacechem')
    key = 'spacechem-smoke' if smoke else 'spacechem'
    suite = tomllib.loads((ROOT/'configs/game_suites'/f'{key}.toml').read_text())
    tasks = {t['name']: t for t in suite['tasks']}
    job = Path(job)
    report = read(job/'game-report/summary.json')
    provenance = read(job/'game-provenance.json')
    validate_report_code(provenance)
    same(provenance['status'], 'complete', 'job provenance')
    same(report['report_code_sha256'], provenance['report_code_sha256'], 'report code')
    same(report['report_runner_version'], RUNNER_VERSION, 'report version')
    same(report['suite'], read(job/'config.json')['job_name'], 'job name')
    result = read(job/'result.json')
    same(result['n_total_trials'], len(tasks), 'scheduled trials')
    if not result['finished_at'] or not result['id']:
        raise ValueError('Require a finished Harbor job')

    plans = read(job/'lock.json')['trials']
    locked = {p['task']['name']: p for p in plans}
    if len(plans) != len(tasks) or locked.keys() != tasks.keys():
        raise ValueError('Expected exactly one locked trial per selected task')
    for p in plans:
        same(p['agent']['name'], report['agent'], 'agent')
        same(p['agent'].get('model_name'), report['model'], 'model')
    frozen = {k: v['task']['digest'] for k, v in locked.items()}
    current = {k: digest(TASKS/k) for k in tasks}
    for name, value in current.items():
        same((TASKS/name/'DIGEST').read_text().strip(), value, name + ' local digest')
    fingerprint = task_set(frozen)
    if frozen != current and fingerprint != PRE_CACHE_FIX[key]:
        raise ValueError('Unknown or mixed task digests')

    rows = report['trials']
    trials = {t['trial']: t for t in rows}
    paths = {p.parent.name: p.parent for p in job.glob('*/result.json')}
    if (len(rows) != len(tasks) or trials.keys() != paths.keys()
            or {r['task'] for r in rows} != tasks.keys()):
        raise ValueError('Require one distinct result and trial for each task')
    records, checked = {}, []
    for trial, path in sorted(paths.items()):
        name = trials[trial]['task']
        config = read(TASKS/name/'tests/instance.json')
        same(config['family'], tasks[name]['family'], name + ' family')
        record = {k: config[k] for k in ('benchmark', 'family', 'seed', 'metric_spec')}
        records[name] = dict(record, digest=frozen[name])
        checked.append(check_trial(path, locked[name], result['id'], config))

    same(report['tasks'], records, 'task manifest')
    # Run the common reducer on verified records, never on summary fields.
    for field, value in aggregate(checked, records).items():
        same(report[field], value, field)
    for row in checked:
        original = trials[row['trial']]
        for field, value in row.items():
            if field != 'artifacts':  # job directories can be relocated
                same(original[field], value, row['task'] + ' ' + field)

    metrics = [r['native_metrics'] for r in checked]
    result = {k: mean(m[k] for m in metrics) for k in
              ('record_proximity', 'sum_score', 'hypervolume_3d', 'frontier_coverage')}
    result.update(suite=suite['name'], task_set_sha256=fingerprint, agent=report['agent'],
                  model=report['model'], puzzles=len(metrics), solved=sum(m['success'] for m in metrics),
                  puzzles_with_new_frontier_points=sum(m['new_frontier_points'] > 0 for m in metrics),
                  new_frontier_points=sum(m['new_frontier_points'] for m in metrics))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    try:
        print(json.dumps(summarize(args.job, args.smoke), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, AssertionError) as exc:
        parser.error(str(exc))
