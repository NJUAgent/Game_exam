"""Validate isolated native payoff and single-hand win metrics."""
import math


def validate_metrics(final, instance):
    m = final['metrics']
    for key in ('success', 'win_score'):
        if type(m[key]) is not int or m[key] not in (0, 1):
            raise ValueError('invalid card outcome')
    if type(m['native_over']) is not bool or final['terminated'] != m['native_over'] or final['truncated']:
        raise ValueError('inconsistent native card ending')
    if type(m['controlled_decisions']) is not int or m['controlled_decisions'] != final['steps']:
        raise ValueError('inconsistent controlled decisions')
    if type(m['native_steps']) is not int or m['native_steps'] < final['steps']:
        raise ValueError('inconsistent native action count')
    if m['controlled_player'] != instance['controlled_player']:
        raise ValueError('inconsistent player seat')
    if type(m['native_return']) not in (int, float) or not math.isfinite(m['native_return']):
        raise ValueError('invalid native return')
    if not math.isclose(final['return'], m['native_return']):
        raise ValueError('inconsistent return')
    if m['native_over']:
        p = m['native_payoffs']
        if not isinstance(p, list) or len(p) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in p):
            raise ValueError('invalid native payoff vector')
        if p[instance['controlled_player']] != m['native_return']:
            raise ValueError('inconsistent native payoff')
    elif m['native_payoffs'] is not None or m['native_return'] != 0:
        raise ValueError('unfinished hand cannot have a terminal payoff')
    expected = bool(m['native_over'] and m['native_return'] > 0)
    if final['success'] != expected or m['success'] != int(expected) or m['win_score'] != int(expected):
        raise ValueError('inconsistent win score')
