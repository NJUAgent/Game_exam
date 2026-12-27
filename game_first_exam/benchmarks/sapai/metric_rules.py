"""Check SAPAI Gym completion scores and extra win/loss validators."""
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
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('SAPAI Gym action count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    for name in ('wins', 'lives', 'turn', 'target_wins', 'losses', 'runs_played',
                 'runs_total', 'runs_won', 'runs_required_success'):
        if type(metrics.get(name)) is not int:
            raise ValueError('invalid SAPAI Gym metric: ' + name)
    runs = int(instance.get('runs') or 1)
    required = int(instance.get('runs_required') or 1)
    if metrics['runs_total'] != runs or not 0 <= metrics['runs_played'] <= runs:
        raise ValueError('SAPAI Gym run count disagrees with the instance')
    if metrics['runs_required_success'] != required:
        raise ValueError('inconsistent SAPAI Gym run requirement')
    if not 0 <= metrics['runs_won'] <= metrics['runs_played']:
        raise ValueError('invalid SAPAI Gym run wins')
    if metrics['target_wins'] != instance['target_wins']:
        raise ValueError('inconsistent SAPAI Gym win target')
    if metrics['max_losses'] != instance['max_losses']:
        raise ValueError('inconsistent SAPAI Gym loss limit')
    if metrics['wins'] < 0 or metrics['wins'] > metrics['target_wins']:
        raise ValueError('invalid SAPAI Gym wins')
    if metrics['lives'] < 0 or metrics['losses'] < 0:
        raise ValueError('invalid SAPAI Gym lives/losses')
    expected_success = int(metrics['runs_played'] == runs and metrics['runs_won'] >= required)
    if success != expected_success:
        raise ValueError('SAPAI Gym success disagrees with the per-run validators')
    # wins and losses describe only the last run. A failed fifth run is allowed.
    if metrics['runs_played'] == runs:
        limit = instance['max_losses']
        last_won = metrics['wins'] == instance['target_wins'] and (
            limit is None or metrics['losses'] <= limit)
        earlier_wins = metrics['runs_won'] - int(last_won)
        if not 0 <= earlier_wins < runs:
            raise ValueError('SAPAI run count contradicts the final run')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid SAPAI Gym native-done flag')
    if metrics['native_done'] != bool(final['terminated']):
        raise ValueError('inconsistent SAPAI Gym native-done flag')
    if final['truncated'] and metrics['native_done']:
        raise ValueError('SAPAI Gym truncation with a native ending')
    if final.get('reason') == 'policy_stop':
        reached = metrics['wins'] == instance['target_wins']
        exceeded = instance['max_losses'] is not None and metrics['losses'] > instance['max_losses']
        if metrics['runs_played'] != runs or not (reached or exceeded):
            raise ValueError('unjustified SAPAI objective stop')
    if metrics['runs_played'] > metrics['native_steps']:
        raise ValueError('SAPAI run without an action')
