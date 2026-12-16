"""Check PokeRL completion scores against the native record."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid PokeRL success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent PokeRL completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native step count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native step limit')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    if type(metrics.get('in_battle')) is not bool or type(metrics.get('battle_seen')) is not bool:
        raise ValueError('invalid PokeRL battle flags')
    family = instance['family']
    if family == 'house-exit':
        if metrics.get('map_id') == metrics.get('start_map_id') and success:
            raise ValueError('house exit scored without a map transition')
        if success and not final['terminated']:
            raise ValueError('house exit scored without the native ending')
    elif family == 'pallet-town':
        if success and (not final['terminated'] or not metrics.get('in_grass')):
            raise ValueError('pallet town scored without reaching the grass')
    else:
        if success and (not final['terminated'] or not metrics.get('battle_seen')):
            raise ValueError('rival battle scored without a battle')
    if final['truncated'] and (success or metrics['native_steps'] != instance['native_max_steps']):
        raise ValueError('truncation without the native step budget')
