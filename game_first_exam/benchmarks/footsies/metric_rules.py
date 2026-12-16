"""Check FootsiesGym completion scores against the native duel record."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid FootsiesGym success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent FootsiesGym completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native step count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native step limit')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    p1 = metrics.get('p1_reward')
    p2 = metrics.get('p2_reward')
    if type(p1) not in (int, float) or type(p2) not in (int, float):
        raise ValueError('invalid FootsiesGym rewards')
    if abs(p1 - metrics['native_return']) > 1e-9:
        raise ValueError('inconsistent FootsiesGym p1 reward')
    winner = metrics.get('winner')
    if winner not in (None, 'p1', 'p2'):
        raise ValueError('invalid FootsiesGym winner')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid FootsiesGym native-done flag')
    if winner is not None and not final['terminated']:
        raise ValueError('FootsiesGym winner without a native ending')
    if success != int(winner == 'p1'):
        raise ValueError('success disagrees with the native duel result')
    if final['truncated'] and (success or metrics['native_steps'] != instance['native_max_steps']):
        raise ValueError('truncation without the native step budget')
