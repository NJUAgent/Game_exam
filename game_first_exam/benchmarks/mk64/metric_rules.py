"""Check Mario Kart 64 completion scores and the extra course/time validators."""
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
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('Mario Kart 64 frame count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    for name in ('lap', 'max_lap', 'courses_played', 'courses_total', 'courses_won'):
        if type(metrics.get(name)) is not int:
            raise ValueError('invalid Mario Kart 64 metric: ' + name)
    if type(metrics.get('race_finished')) is not bool or type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid Mario Kart 64 flags')
    if type(metrics.get('elapsed_seconds')) not in (int, float):
        raise ValueError('invalid elapsed seconds')
    if metrics['native_done'] != bool(final['terminated']):
        raise ValueError('inconsistent Mario Kart 64 native-done flag')
    family = instance['family']
    phases = len(instance['courses']) if instance['courses'] else 1
    if metrics['courses_total'] != phases or not 0 <= metrics['courses_played'] <= phases:
        raise ValueError('Mario Kart 64 phase count disagrees with the instance')
    if not 0 <= metrics['courses_won'] <= metrics['courses_played']:
        raise ValueError('invalid Mario Kart 64 course wins')
    complete = metrics['courses_played'] == phases
    if family == 'luigi-lap1':
        expected = int(complete and metrics['max_lap'] >= 2)
    elif family == 'luigi-3laps':
        expected = int(complete and metrics['race_finished'] and metrics['max_lap'] >= 3)
    elif family == 'luigi-target':
        target = instance['target_time_s']
        expected = int(complete and metrics['race_finished'] and metrics['max_lap'] >= 3
                       and metrics['elapsed_seconds'] <= target + 1e-9)
        if metrics.get('target_time_s') != target:
            raise ValueError('inconsistent Mario Kart 64 target time')
    else:
        expected = int(complete and metrics['courses_won'] == phases)
        if phases != 3:
            raise ValueError('the Expert exam must count three hidden courses')
    if success != expected:
        raise ValueError('Mario Kart 64 success disagrees with the recorded validator')
    if success and not final['terminated']:
        raise ValueError('Mario Kart 64 success without an objective ending')
    if final['truncated'] and success:
        raise ValueError('Mario Kart 64 truncation with a success')
