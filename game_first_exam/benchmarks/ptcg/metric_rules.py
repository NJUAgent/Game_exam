"""Check PTCG win/completion scores against the native outcome."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    win = metrics['win']
    if type(win) is not int or win not in {0, 1}:
        raise ValueError('unknown native win')
    if win and not final['terminated']:
        raise ValueError('win without a completed match')
    if final['success'] != bool(win):
        raise ValueError('inconsistent success flag')
    if type(metrics['completion_score']) is not int or metrics['completion_score'] != 100 * win:
        raise ValueError('inconsistent completion score')
    if type(metrics['native_steps']) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native action count')
    if metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
