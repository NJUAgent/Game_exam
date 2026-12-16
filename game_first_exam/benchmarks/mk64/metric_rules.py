"""Check Mario Kart 64 completion scores against the native record."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid Mario Kart 64 success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent Mario Kart 64 completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native frame count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native frame limit')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    lap = metrics.get('lap')
    max_lap = metrics.get('max_lap')
    if type(lap) is not int or type(max_lap) is not int or lap < 1 or max_lap < lap:
        raise ValueError('invalid Mario Kart 64 lap counters')
    if type(metrics.get('race_finished')) is not bool:
        raise ValueError('invalid Mario Kart 64 race-finished flag')
    family = instance['family']
    if family == 'luigi-lap1':
        if success != int(max_lap >= 2):
            raise ValueError('success disagrees with the first-lap evidence')
    elif family == 'luigi-3laps':
        if success and (not metrics['race_finished'] or max_lap < 3):
            raise ValueError('three-lap exam scored without finishing the race')
    else:
        target = instance['target_time_s']
        if success and (not metrics['race_finished'] or max_lap < 3):
            raise ValueError('target-time exam scored without finishing the race')
        if success and metrics.get('elapsed_seconds', target + 1) > target + 1e-9:
            raise ValueError('target-time exam scored over the target time')
    if final['truncated'] and (success or metrics['native_steps'] != instance['native_max_steps']):
        raise ValueError('truncation without the native frame budget')
