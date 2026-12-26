"""Rebuild the frozen frontier in a separate offline verifier."""
import math
from scoring import frontier, scores
from simulation import simulate


def validate_metrics(final, instance):
    metrics = final['metrics']
    runs = metrics['runs']
    if type(runs) is not int or not 0 <= runs <= final['steps'] // 2:
        raise ValueError('Impossible simulation count')
    designs = metrics['designs']
    if not isinstance(designs, list) or len(designs) > runs or bool(designs) != final['success']:
        raise ValueError('Inconsistent successful runs')
    pts = []
    for row in designs:
        actual = simulate(instance['env_id'], row['ce'])
        if actual['status'] != 'solved' or actual['score'] != row['score']:
            raise ValueError('Replay failed or scores differ')
        pts.append(tuple(actual['score']))
    if pts != frontier(pts):
        raise ValueError('Duplicate, unsorted or dominated design')
    expected = scores(pts, instance['archive'])
    if metrics != dict(expected, designs=designs, runs=runs):
        raise ValueError('Incorrect archive comparison')
    if not math.isclose(final['return'], expected['record_proximity'], abs_tol=1e-9):
        raise ValueError('Incorrect cumulative reward')
