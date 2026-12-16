"""Check SAPAI Gym completion scores against the native player record."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid SAPAI Gym success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent SAPAI Gym completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native action count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native action limit')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    wins = metrics.get('wins')
    lives = metrics.get('lives')
    turn = metrics.get('turn')
    if type(wins) is not int or type(lives) is not int or type(turn) is not int:
        raise ValueError('invalid SAPAI Gym player counters')
    if metrics.get('target_wins') != instance['target_wins']:
        raise ValueError('inconsistent SAPAI Gym win target')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid SAPAI Gym native-done flag')
    if success != int(wins >= instance['target_wins']):
        raise ValueError('success disagrees with the frozen win target')
    if success and not final['terminated']:
        raise ValueError('SAPAI Gym success without the native/objective ending')
    if final['terminated'] and not success and not metrics['native_done']:
        raise ValueError('SAPAI Gym ending without a native ending or objective')
    if final['truncated'] and (success or metrics['native_steps'] != instance['native_max_steps']):
        raise ValueError('truncation without the native action budget')
