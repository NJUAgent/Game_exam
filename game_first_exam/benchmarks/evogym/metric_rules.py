"""Check Evolution Gym completion scores and extra task validators."""
import math


def _number(value):
    return type(value) in (float, int) and math.isfinite(value)


def _held_objective(m, platform):
    """Recount consecutive qualifying frames from the sealed tail of the episode."""
    steps, required = m['native_steps'], m['hold_steps']
    window = m.get('support_window')
    if not isinstance(window, list) or len(window) != min(steps, required):
        raise ValueError('missing EvoGym support samples')
    crossing = m.get('crossing')
    if crossing is not None:
        if not platform or not isinstance(crossing, list) or len(crossing) != 3:
            raise ValueError('unexpected gap crossing')
        step, x, bottom = crossing
        if (type(step) is not int or not 1 <= step <= steps
                or not _number(x) or not 2.0 <= x <= 2.1 or x > m['max_com_x']
                or not _number(bottom) or not 0.81 < bottom <= m['max_com_y']):
            raise ValueError('invalid gap crossing')

    streak = 0
    for t, sample in enumerate(window, steps - len(window) + 1):
        if not isinstance(sample, list) or len(sample) != 5 or not all(map(_number, sample)):
            raise ValueError('invalid EvoGym support sample')
        x, y, left, right, bottom = sample
        if not (left <= x <= right and bottom <= y and x <= m['max_com_x']
                and m['min_com_y'] <= y <= m['max_com_y']):
            raise ValueError('inconsistent EvoGym bounds')
        if platform:
            if crossing and t == crossing[0] and [x, bottom] != crossing[1:]:
                raise ValueError('inconsistent gap crossing')
            held = (crossing is not None and crossing[0] < t and x >= m['target_x']
                    and left >= 2.1 and right <= 3.1 and abs(bottom - m['min_height']) <= 0.01)
        else:
            held = (y >= m['target_height'] and bottom >= m['min_height']
                    and left <= 0.105 and right >= 0.595)
        streak = streak + 1 if held else 0
    if window and window[-1][:2] != [m['robot_com_x'], m['robot_com_y']]:
        raise ValueError('support samples disagree with final position')
    if (m['hold_streak'] != streak or not streak <= m['best_hold_streak'] <= min(steps, required)
            or (m['best_hold_streak'] == required and streak != required)):
        raise ValueError('inconsistent EvoGym hold duration')
    return streak == required


def _caught(m):
    """Recompute approach, floor clearance and uninterrupted support from the sealed trajectory."""
    samples = m.get('catch_samples')
    if not isinstance(samples, list) or len(samples) != m['native_steps']:
        raise ValueError('missing Catcher samples')
    approach_x = None
    dropped = False
    streak = best = 0
    for step, row in enumerate(samples, 1):
        if not isinstance(row, list) or len(row) != 8 or not all(map(_number, row)):
            raise ValueError('invalid Catcher geometry')
        x, px, py, bottom, left, ly, right, ry = row
        if bottom > py or x > m['max_com_x']:
            raise ValueError('inconsistent Catcher positions')
        if approach_x is None and py < 1.0:
            approach_x = x
        if bottom <= 0.12:
            dropped = True
        supported = (left <= px <= right and abs(ly - ry) <= 0.02
                     and abs(bottom - (ly + ry) / 2) <= 0.01)
        if (approach_x is not None and approach_x >= m['target_x'] and not dropped
                and py >= m['min_height'] and supported):
            streak += 1
        else:
            streak = 0
        best = max(streak, best)
        if streak == m['hold_steps'] and step != len(samples):
            raise ValueError('Catcher continued after completion')
    if samples and samples[-1][:3] != [m['robot_com_x'], m['package_x'], m['package_y']]:
        raise ValueError('Catcher final position mismatch')
    if (m['descended'] != (approach_x is not None) or m['hold_streak'] != streak
            or m['best_hold_streak'] != best):
        raise ValueError('inconsistent Catcher progress')
    return streak == m['hold_steps']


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
    expected_dim = {'body2x3': 3, 'tray6x6': 12, 'jumper3x3': 7, 'climber5x5': 25}[instance['body_profile']]
    if metrics.get('action_dim') != expected_dim:
        raise ValueError('inconsistent EvoGym action dimension')
    for name in ('native_done', 'native_terminated', 'native_truncated', 'descended'):
        if type(metrics.get(name)) is not bool:
            raise ValueError('invalid EvoGym flag: ' + name)
    for name in ('robot_com_x', 'robot_com_y', 'max_com_x', 'max_com_y', 'min_com_y'):
        if not _number(metrics.get(name)):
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
        expected = int(_caught(metrics) and not metrics['native_terminated'])
    elif family in ('platformjumper-hard', 'climber-expert'):
        platform = family == 'platformjumper-hard'
        held = _held_objective(metrics, platform)
        expected = int(held and not metrics['native_terminated']
                       and (not platform or metrics['min_com_y'] >= 0.4))
    else:
        raise ValueError('unsupported EvoGym family')
    if success != expected or (success and final['steps'] == 0):
        raise ValueError('EvoGym success disagrees with the extra validators')
    if (metrics['native_terminated'] != final['terminated']
            or metrics['native_truncated'] != final['truncated']
            or metrics['native_done'] != (final['terminated'] or final['truncated'])):
        raise ValueError('EvoGym native ending disagrees with the final record')
    # Preserve the service precedence on the last step: native termination,
    # native truncation, exam objective, then the public action cap.
    if final['terminated']:
        reasons = {'native_terminated'}
    elif final['truncated']:
        reasons = {'native_truncated'}
    elif success:
        reasons = {'policy_stop'}
    elif final['steps'] == instance['max_steps']:
        reasons = {'step_limit'}
    else:
        reasons = {'time_limit', 'agent_finished'}
    if final['reason'] not in reasons:
        raise ValueError('EvoGym end reason disagrees with native state or exam objective')
