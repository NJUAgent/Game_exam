"""Check Animal-AI completion scores and extra task validators."""
import math


def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid Animal-AI success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent Animal-AI completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native action count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native action limit')
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('Animal-AI action count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or not math.isfinite(metrics['native_return']) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    for name in ('goal_collected', 'bad_collected', 'button_reached', 'checkpoint_passed',
                 'native_done', 'native_terminated', 'native_truncated'):
        if type(metrics.get(name)) is not bool:
            raise ValueError('invalid Animal-AI flag: ' + name)
    for name in ('max_elevation', 'min_reward', 'health'):
        if type(metrics.get(name)) not in (int, float) or not math.isfinite(metrics[name]):
            raise ValueError('invalid Animal-AI metric: ' + name)
    if metrics.get('min_elevation') != instance['min_elevation']:
        raise ValueError('inconsistent Animal-AI elevation threshold')
    if metrics.get('goal_reward_threshold') != instance['goal_reward_threshold']:
        raise ValueError('inconsistent Animal-AI goal reward threshold')
    if metrics.get('bad_reward_threshold') != instance['bad_reward_threshold']:
        raise ValueError('inconsistent Animal-AI bad reward threshold')
    for name in ('goal_step', 'bad_step', 'button_step', 'checkpoint_step'):
        value = metrics.get(name)
        if value is not None and (type(value) is not int or not 1 <= value <= final['steps']):
            raise ValueError('invalid Animal-AI step marker: ' + name)
    if metrics['goal_collected'] != (metrics['goal_step'] is not None):
        raise ValueError('Animal-AI goal flag disagrees with goal step')
    if metrics['bad_collected'] != (metrics['bad_step'] is not None):
        raise ValueError('Animal-AI bad flag disagrees with bad step')
    if metrics['button_reached'] != (metrics['button_step'] is not None):
        raise ValueError('Animal-AI button flag disagrees with button step')
    if metrics['checkpoint_passed'] != (metrics['checkpoint_step'] is not None):
        raise ValueError('Animal-AI checkpoint flag disagrees with checkpoint step')
    if (metrics['native_terminated'] != final['terminated']
            or metrics['native_truncated'] != final['truncated']
            or metrics['native_done'] != (final['terminated'] or final['truncated'])):
        raise ValueError('Animal-AI native ending disagrees with the final record')
    if metrics['bad_collected'] != (metrics['min_reward'] <= instance['bad_reward_threshold']):
        raise ValueError('Animal-AI bad event disagrees with minimum reward')
    if metrics['goal_collected'] and metrics['goal_step'] != final['steps']:
        raise ValueError('GoodGoal must end the episode')
    family = instance['family']
    if family == 'goal-easy':
        expected_condition = metrics['goal_collected']
    elif family == 'ramp-medium':
        expected_condition = (metrics['goal_collected']
                              and metrics['max_elevation'] >= instance['min_elevation'])
    elif family == 'detour-hard':
        expected_condition = (metrics['goal_collected'] and metrics['checkpoint_passed']
                              and metrics['checkpoint_step'] <= metrics['goal_step'])
    elif family == 'button-expert':
        expected_condition = (metrics['goal_collected'] and metrics['button_reached']
                              and metrics['button_step'] <= metrics['goal_step'])
    else:
        raise ValueError('unsupported Animal-AI family')
    expected = int(not metrics['bad_collected'] and expected_condition)
    if success != expected:
        raise ValueError('Animal-AI success disagrees with the extra validators')
    if success == 1:
        if metrics['bad_collected']:
            raise ValueError('Animal-AI success with a bad reward')
        if final['truncated'] or not final['terminated']:
            raise ValueError('Animal-AI success without objective termination')
        if metrics['native_steps'] < 1:
            raise ValueError('Animal-AI success without actions')
    if final['truncated'] and success:
        raise ValueError('Animal-AI truncation marked as success')
