"""Check YGOEnv completion scores against the recorded duel series."""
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
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('YGOEnv decision count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    if metrics.get('final_reward') is not None and type(metrics.get('final_reward')) not in (int, float):
        raise ValueError('invalid final reward')
    if metrics.get('winner') not in (None, 0, 1):
        raise ValueError('invalid YGOEnv winner')
    if metrics.get('win_reason') is not None and type(metrics.get('win_reason')) is not int:
        raise ValueError('invalid YGOEnv win reason')
    for name in ('duels_played', 'duels_total', 'duels_won', 'duels_required'):
        if type(metrics.get(name)) is not int:
            raise ValueError('invalid YGOEnv duel counter: ' + name)
    duels = int(instance.get('duels_total') or 1)
    required = int(instance.get('duels_required') or 1)
    if metrics['duels_total'] != duels or not 0 <= metrics['duels_played'] <= duels:
        raise ValueError('YGOEnv duel count disagrees with the instance')
    if metrics['duels_required'] != required:
        raise ValueError('inconsistent YGOEnv duel requirement')
    if not 0 <= metrics['duels_won'] <= metrics['duels_played']:
        raise ValueError('invalid YGOEnv duel wins')
    expected_success = int(metrics['duels_played'] == duels and metrics['duels_won'] >= required)
    if success != expected_success:
        raise ValueError('YGOEnv success disagrees with the duel results')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid YGOEnv native-done flag')
    if metrics['native_done'] != bool(final['terminated']):
        raise ValueError('inconsistent YGOEnv native-done flag')
    if final['truncated'] and metrics['native_done']:
        raise ValueError('YGOEnv truncation with a native ending')
    if metrics['duels_played'] > metrics['native_steps']:
        raise ValueError('YGOEnv duel without a decision')
    if metrics['native_done']:
        if type(metrics['winner']) is not int or not metrics['final_reward']:
            raise ValueError('missing final native outcome')
        if instance['play_mode'] != 'self' and (metrics['winner'] == 0) != (metrics['final_reward'] > 0):
            raise ValueError('native reward disagrees with seat 0 result')
    elif metrics['winner'] is not None or metrics['final_reward'] is not None:
        raise ValueError('unfinished duel cannot have a winner')
    if metrics['duels_played'] == duels:
        previous = metrics['duels_won'] - int(metrics['winner'] == 0)
        if not 0 <= previous < duels:
            raise ValueError('YGOEnv duel results contradict final winner')
