"""Eligibility for the complete Billiards suite, using Harbor's audited GameRecords report."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def ranked_score(summary, digests):
    """A valid report for a filtered plan can still cover fewer than 66 questions."""
    from game_run_status import report_complete

    if (not report_complete(summary) or not summary.get('require_isolation')
            or summary['harbor_version'] != '0.31.0' or not summary.get('model')
            or summary['agent'] in ('oracle', 'nop')):
        raise ValueError('require a complete, restricted Harbor 0.31.0 model evaluation')
    tasks = summary['tasks']
    if len(digests) != 66 or tasks.keys() != digests.keys():
        raise ValueError('require exactly the frozen 66 Billiards questions')
    for name, record in tasks.items():
        delivery = record['instruction']
        if (delivery.get('exam_digest') != digests[name] or delivery['agent_type'] != 'coding'
                or delivery['selected_by'] != 'agent_type' or delivery['extra_instructions']):
            raise ValueError(f'{name}: incompatible source or instruction delivery')
    if len(summary['trials']) != 66 or any(row['resource_enforced'] != 1 for row in summary['trials']):
        raise ValueError('require enforced resource limits')
    group = summary['benchmarks']['billiards']
    if (group['valid'] != 66 or not group['complete'] or group['macro_by'] != 'family'
            or group['macro_primary_score'] is None):
        raise ValueError('incomplete Billiards score')
    return group['macro_primary_score']


def main():
    sys.path.insert(0, str(ROOT / 'scripts'))
    from game_evidence import read_job
    from game_reports import write_harbor_report
    from prepare_games import load_suite

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    args = parser.parse_args()
    config, _, _ = read_job(args.job)
    if (config.timeout_multiplier != 1 or config.agent_timeout_multiplier not in (None, 1)
            or config.agents[0].override_timeout_sec is not None
            or config.agents[0].max_timeout_sec is not None):
        raise ValueError('use the frozen time budgets')
    suite, plans = load_suite('billiards')
    digests = {name: (exam.path / 'DIGEST').read_text().strip() for name, exam in plans.items()}
    summary = write_harbor_report(args.job)
    print(json.dumps({'suite': suite['name'], 'macro_primary_score': ranked_score(summary, digests)}))


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        raise SystemExit(f'Ineligible Billiards run: {exc}') from exc
