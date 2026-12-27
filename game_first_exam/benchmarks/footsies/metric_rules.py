"""Check FootsiesGym completion scores against the recorded multi-duel record."""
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
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('FootsiesGym step count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    p1 = metrics.get('p1_reward')
    p2 = metrics.get('p2_reward')
    if type(p1) not in (int, float) or type(p2) not in (int, float):
        raise ValueError('invalid FootsiesGym rewards')
    if abs(p1 - metrics['native_return']) > 1e-9:
        raise ValueError('inconsistent FootsiesGym p1 reward')
    total_games = len(instance['opponents']) if instance['opponents'] else 1
    played = metrics.get('phases_played')
    won = metrics.get('phases_won')
    terminated = metrics.get('phases_terminated')
    for name, value in (('phases_total', total_games), ('phases_played', played),
                        ('phases_won', won), ('phases_terminated', terminated),
                        ('wins_required', instance['wins_required'])):
        if type(metrics.get(name)) is not int:
            raise ValueError('invalid FootsiesGym phase counters')
    if metrics['phases_total'] != total_games or not 0 <= played <= total_games:
        raise ValueError('FootsiesGym phase count disagrees with the instance')
    if not 0 <= won <= terminated <= played:
        raise ValueError('invalid FootsiesGym per-game counters')
    if metrics['wins_required'] != instance['wins_required']:
        raise ValueError('inconsistent FootsiesGym win requirement')
    expected_success = int(played == total_games and won >= instance['wins_required'])
    if success != expected_success:
        raise ValueError('FootsiesGym success disagrees with the per-game results')
    results = metrics.get('phase_results')
    if not isinstance(results, list) or len(results) != played:
        raise ValueError('missing FootsiesGym duel results')
    limit = instance['phase_max_steps']
    for row in results:
        if not isinstance(row, dict) or type(row.get('steps')) is not int or not 1 <= row['steps'] <= limit:
            raise ValueError('invalid duel length')
        if any(type(row.get(k)) not in (float, int) or row[k] not in (-1, 0, 1) for k in ('p1', 'p2')):
            raise ValueError('invalid native duel reward')
        if (row['p1'] != -row['p2'] or row.get('win') != int(row['p1'] > 0)
                or row.get('terminated') not in (0, 1)
                or not row['terminated'] and (row['steps'] != limit or row['p1'] != 0)):
            raise ValueError('inconsistent duel outcome')
    remaining = final['steps'] - sum(r['steps'] for r in results)
    complete = played == total_games
    if (not 0 <= remaining < (1 if complete else limit)
            or sum(r['win'] for r in results) != won
            or sum(r['terminated'] for r in results) != terminated
            or sum(r['p1'] for r in results) != p1 or p2 != -p1):
        raise ValueError('duel totals disagree with sealed metrics')
    winner = None if not complete or p1 == 0 else 'p1' if p1 > 0 else 'p2'
    if metrics.get('winner') != winner:
        raise ValueError('incorrect native series winner')
    if bool(final['terminated']) != (complete and bool(results[-1]['terminated'])):
        raise ValueError('inconsistent series ending')
    if complete and bool(final['truncated']) == bool(final['terminated']):
        raise ValueError('invalid final duel truncation')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid FootsiesGym native-done flag')
    if metrics['native_done'] != bool(final['terminated']):
        raise ValueError('inconsistent FootsiesGym native-done flag')
    if final['truncated'] and metrics['native_done']:
        raise ValueError('FootsiesGym truncation with a native ending')
