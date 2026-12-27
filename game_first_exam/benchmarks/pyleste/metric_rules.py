"""Check Pyleste completion scores and native room evidence."""
OUTCOMES = (None, 'exited', 'dead')


def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid Pyleste success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent Pyleste completion score')
    frames = metrics.get('native_frames')
    if type(frames) is not int or frames != final['steps']:
        raise ValueError('inconsistent native frame count')
    if metrics.get('native_max_frames') != instance['native_max_steps']:
        raise ValueError('inconsistent native frame limit')
    if not 0 <= frames <= instance['native_max_steps']:
        raise ValueError('Pyleste frame count outside the budget')
    if type(final['return']) not in (int, float) or final['return'] != success:
        raise ValueError('Pyleste return must equal the exit reward')
    outcome = metrics.get('outcome')
    if outcome not in OUTCOMES:
        raise ValueError('unknown Pyleste outcome')
    if success != int(outcome == 'exited'):
        raise ValueError('success disagrees with the room-exit evidence')
    if final['terminated']:
        if outcome is None:
            raise ValueError('native ending without a native outcome')
        if outcome == 'dead' and success:
            raise ValueError('death scored as success')
    elif outcome is not None:
        raise ValueError('native outcome without a native ending')
    if final['truncated'] and (outcome is not None or frames != instance['native_max_steps']):
        raise ValueError('truncation without the native frame budget')
