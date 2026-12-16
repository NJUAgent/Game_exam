"""Check YGOEnv completion scores against the native duel result."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid YGOEnv success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent YGOEnv completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native decision count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native decision limit')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid YGOEnv native-done flag')
    winner = metrics.get('winner')
    final_reward = metrics.get('final_reward')
    if winner is not None and winner not in (0, 1):
        raise ValueError('invalid YGOEnv winner')
    if final['terminated']:
        if not metrics['native_done'] or winner not in (0, 1) or final_reward is None:
            raise ValueError('YGOEnv native ending without a decided duel result')
    else:
        if winner is not None or final_reward is not None:
            raise ValueError('YGOEnv winner without a native ending')
    if success != int(final['terminated'] and winner == 0):
        raise ValueError('success disagrees with the native duel result')
    if final['truncated'] and (success or metrics['native_steps'] != instance['native_max_steps']):
        raise ValueError('truncation without the native decision budget')
