"""Summarize a complete, single-agent SpaceChem GameRecords job."""
import argparse
import json
from pathlib import Path
from statistics import mean
import tomllib


def summarize(report, suite):
    expected = {t['name'] for t in suite['tasks']}
    trials = report['trials']
    if (not report['complete'] or len(trials) != len(expected)
            or {t['task'] for t in trials} != expected
            or not all(t['valid'] and t['primary_metric'] == 'record_proximity' for t in trials)):
        raise ValueError('Require a complete SpaceChem job with exactly one valid attempt per selected task')
    rows = [t['native_metrics'] for t in trials]
    result = {key: mean(r[key] for r in rows) for key in
              ('record_proximity', 'sum_score', 'hypervolume_3d', 'frontier_coverage')}
    result.update(suite=suite['name'], agent=report['agent'], model=report['model'], puzzles=len(rows),
                  solved=sum(r['success'] for r in rows),
                  puzzles_with_new_frontier_points=sum(r['new_frontier_points'] > 0 for r in rows),
                  new_frontier_points=sum(r['new_frontier_points'] for r in rows))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    name = 'spacechem-smoke' if args.smoke else 'spacechem'
    suite = Path(__file__).resolve().parents[3]/'configs/game_suites'/f'{name}.toml'
    report = json.loads((args.job/'game-report/summary.json').read_text())
    print(json.dumps(summarize(report, tomllib.loads(suite.read_text())), indent=2))
