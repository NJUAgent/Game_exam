"""Validate native bank scoring; no claim of independent trajectory replay."""
import math
def validate_metrics(final, instance):
    m = final['metrics']
    for k in ('finished', 'bankrupt'):
        if type(m[k]) is not bool: raise ValueError('invalid native flags')
    complete = m['finished'] and not m['bankrupt']
    if type(m['success']) is not int or m['success'] != int(complete) or final['success'] != complete:
        raise ValueError('inconsistent native completion')
    if type(m['native_steps']) is not int or m['native_steps'] != final['steps']:
        raise ValueError('inconsistent native tool count')
    if m['sim_days'] != instance['native_sim_days'] or type(m['days_operated']) is not int:
        raise ValueError('inconsistent native horizon')
    if type(m['final_balance']) not in (int, float) or not math.isfinite(m['final_balance']):
        raise ValueError('invalid native balance')
    expected = max(0., m['final_balance']) if complete else 0.
    if m['bank_score'] != expected or m['native_return'] != 0 or final['return'] != 0:
        raise ValueError('inconsistent native score')
    if final['terminated'] != bool(m['finished'] or m['bankrupt']) or final['truncated']:
        raise ValueError('inconsistent native termination')
