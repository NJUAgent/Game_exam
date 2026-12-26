"""Reconcile a complete SpaceChem Harbor job with sealed designs before scoring."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'game_first_exam/runtime')]
from game_reports import aggregate, summarize_trial, write_harbor_report
from game_runtime import RUNNER_VERSION, validate_report_code
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from task_conventions import digest

TASKS = ROOT / 'game_first_exam/tasks/spacechem'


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
    """Rebuild the Harbor report without ever overwriting the supplied evidence."""
    from game_evidence import PROVENANCE_SCHEMA
    job = Path(job).resolve()
    provenance = read(job/'game-provenance.json')
    same(provenance['schema'], PROVENANCE_SCHEMA, 'provenance schema')
    same(provenance['status'], 'complete', 'job provenance')
    same(provenance['runtime']['game_network'], 'restricted', 'network')
    with TemporaryDirectory() as tmp:
        rebuilt = write_harbor_report(job, output=tmp)
    same(rebuilt['harbor_version'], '0.31.0', 'Harbor version')
    same(rebuilt['report_status'], 'complete', 'audit')
    same(read(job/'game-report/summary.json'), rebuilt, 'saved report')
    for row in rebuilt['trials']:
        check_recording(job/row['trial']/'artifacts/data')
    return reconcile(job, smoke, rebuilt)


def check_recording(data):
    """Reject missing, unfinished or mismatched live evidence, even for NOP."""
    from imageio_ffmpeg import get_ffmpeg_exe
    from PIL import Image

    final = read(data/'final.json')
    same(read(data/'recording.json'), dict(video_source='live', render_error=None), 'recording')
    with (data/'episode.jsonl').open() as stream:
        events = map(json.loads, stream)
        same(next(events, None), dict(event='start', instance_sha256=final['instance_sha256']), 'start')
        steps, total, rejected = 0, 0., 0
        for event in events:
            if event['event'] == 'final':
                same(event, dict(event='final', **final), 'terminal event')
                if stream.read().strip():
                    raise ValueError('Trailing actions after terminal event')
                break
            if event['event'] == 'request_rejected':
                rejected += 1
                continue
            steps += 1
            same([event['event'], event['step']], ['step', steps], 'action sequence')
            total += event['reward']
        else:
            raise ValueError('Missing terminal event')
    same([steps, total, rejected], [final['steps'], final['return'], final['invalid_actions']], 'trajectory')
    # The shared live recorder writes one frame at initialization and one per accepted step.
    movie = subprocess.run(
        [get_ffmpeg_exe(), '-nostdin', '-v', 'error', '-xerror', '-threads', '1',
         '-i', str(data/'replay.mp4'), '-map', '0:v:0', '-progress', 'pipe:1', '-f', 'null', '-'],
        capture_output=True, text=True)
    if movie.returncode:
        raise ValueError('Invalid replay video')
    progress = dict(line.split('=', 1) for line in movie.stdout.splitlines() if '=' in line)
    same(progress.get('progress'), 'end', 'replay decoding')
    same(int(progress.get('frame', 0)), steps + 1, 'replay frame count')
    with Image.open(data/'replay.last.png') as frame:
        frame.verify()


def reconcile(job, smoke, report):
    load_schema('spacechem')
    key = 'spacechem-smoke' if smoke else 'spacechem'
    suite = tomllib.loads((ROOT/'configs/game_suites'/f'{key}.toml').read_text())
    tasks = {t['name']: t for t in suite['tasks']}
    job = Path(job)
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
        same(p['agent'].get('import_path') or p['agent']['name'], report['agent'], 'agent')
        same(p['agent'].get('model_name'), report['model'], 'model')
    frozen = {k: v['task']['digest'] for k, v in locked.items()}
    current = {k: digest(TASKS/k) for k in tasks}
    for name, value in current.items():
        same((TASKS/name/'DIGEST').read_text().strip(), value, name + ' local digest')
    # Harbor locks the restricted copy. Bind it back to the source Exam.
    fingerprint = task_set(current)
    for name, plan in locked.items():
        record = report['tasks'][name]
        same(record['digest'], frozen[name], name + ' staged digest')
        same(record['instruction']['source'], 'instruction.md', name + ' prompt source')
        expected = hashlib.sha256((TASKS/name/'instruction.md').read_bytes()).hexdigest()
        same(record['instruction']['source_sha256'], expected, name + ' prompt digest')
        same(record['instruction']['exam_digest'], current[name], name + ' source digest')
        staged = Path(plan['task']['path'])
        same(digest(staged), frozen[name], name + ' staged contents')
        same(read(staged/'tests/instance.json'), read(TASKS/name/'tests/instance.json'), name + ' instance')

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
        records[name] = report['tasks'][name]
        checked.append(check_trial(path, locked[name], result['id'], config))

    # Run the common reducer on verified records, never on summary fields.
    for field, value in aggregate(checked, records).items():
        same(report[field], value, field)
    for row in checked:
        original = trials[row['trial']]
        for field, value in row.items():
            if field not in ('artifacts', 'evidence_complete', 'evidence_gaps'):  # checked by Harbor above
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
    except (OSError, ValueError, KeyError, TypeError, AssertionError, RuntimeError) as exc:
        parser.error(str(exc))
