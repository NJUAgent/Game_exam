"""Check Evolution Gym completion scores and extra task validators."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid EvoGym success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent EvoGym completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native action count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native action limit')
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('EvoGym action count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    expected_dim = {'body2x3': 3, 'body6x16': 16}[instance['body_profile']]
    if metrics.get('action_dim') != expected_dim:
        raise ValueError('inconsistent EvoGym action dimension')
    for name in ('native_done', 'native_terminated', 'native_truncated', 'descended'):
        if type(metrics.get(name)) is not bool:
            raise ValueError('invalid EvoGym flag: ' + name)
    for name in ('robot_com_x', 'robot_com_y', 'max_com_x', 'max_com_y', 'min_com_y'):
        if type(metrics.get(name)) not in (int, float):
            raise ValueError('invalid EvoGym metric: ' + name)
    for name in ('target_x', 'target_height', 'min_height'):
        if metrics.get(name) != instance[name]:
            raise ValueError('inconsistent EvoGym threshold: ' + name)
    for name in ('hold_steps',):
        if metrics.get(name) != instance[name]:
            raise ValueError('inconsistent EvoGym hold requirement')
    for name in ('package_x', 'package_y'):
        if metrics.get(name) is not None and type(metrics[name]) not in (int, float):
            raise ValueError('invalid EvoGym package metric: ' + name)
    for name in ('hold_streak', 'best_hold_streak'):
        if type(metrics.get(name)) is not int or metrics[name] < 0:
            raise ValueError('invalid EvoGym hold metric: ' + name)
    family = instance['family']
    if family == 'walker-easy':
        if metrics['package_x'] is not None or metrics['package_y'] is not None:
            raise ValueError('walker reports package state')
        expected = int(not metrics['native_terminated']
                       and metrics['max_com_x'] >= instance['target_x'])
    elif family == 'catcher-medium':
        expected = int(not metrics['native_terminated']
                       and metrics['descended']
                       and metrics['best_hold_streak'] >= instance['hold_steps']
                       and metrics['package_y'] is not None)
    elif family == 'platformjumper-hard':
        expected = int(not metrics['native_terminated']
                       and metrics['max_com_x'] >= instance['target_x']
                       and metrics['min_com_y'] >= 0.4)
    elif family == 'climber-expert':
        expected = int(not metrics['native_terminated']
                       and metrics['max_com_y'] >= instance['target_height'])
    else:
        raise ValueError('unsupported EvoGym family')
    if success == 1:
        if metrics['native_terminated']:
            raise ValueError('EvoGym success with a native failure termination')
        if final['truncated'] or not final['terminated']:
            raise ValueError('EvoGym success without objective termination')
        if metrics['native_steps'] < 1:
            raise ValueError('EvoGym success without actions')
    if metrics['native_terminated'] and success:
        raise ValueError('EvoGym native failure marked as success')
    if success != expected:
        raise ValueError('EvoGym success disagrees with the extra validators')
    if final['truncated'] and metrics['native_done']:
        # The native env may truncate exactly at the episode limit; this is allowed only with success=0.
        if success:
            raise ValueError('EvoGym truncation with success')
