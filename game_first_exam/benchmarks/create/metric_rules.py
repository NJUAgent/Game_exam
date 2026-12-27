"""Check CREATE completion scores and extra tool/chain validators."""
import math


def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid CREATE success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent CREATE completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native action count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native action limit')
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('CREATE action count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or not math.isfinite(metrics['native_return']) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    for name in ('goal_hit', 'target_hit'):
        if type(metrics.get(name)) is not int or metrics[name] not in (0, 1):
            raise ValueError('invalid CREATE metric: ' + name)
    for name in ('placed_tools', 'min_tools', 'marker_goal_hits', 'target_goal_hits',
                 'marker_goals_required', 'target_goals_required', 'invalid_actions',
                 'blocked_actions'):
        if type(metrics.get(name)) is not int or metrics[name] < 0:
            raise ValueError('invalid CREATE metric: ' + name)
    for name in ('marker_hit_target', 'chain_order_ok', 'native_done'):
        if type(metrics.get(name)) is not bool:
            raise ValueError('invalid CREATE flag: ' + name)
    if metrics['min_tools'] != instance['min_tools']:
        raise ValueError('inconsistent CREATE minimum tools')
    if metrics['marker_goals_required'] != instance['required_marker_goals']:
        raise ValueError('inconsistent CREATE marker goal requirement')
    if metrics['target_goals_required'] != instance['required_target_goals']:
        raise ValueError('inconsistent CREATE target goal requirement')
    if metrics['native_done'] != final['terminated'] or final['truncated']:
        raise ValueError('CREATE native ending disagrees with the final record')
    if (final['reason'] == 'policy_stop') != (bool(metrics['goal_hit']) and not metrics['native_done']):
        raise ValueError('CREATE policy stop requires a nonterminal goal')
    for name in ('placed_tools', 'invalid_actions', 'blocked_actions'):
        if metrics[name] > final['steps']:
            raise ValueError('CREATE count exceeds accepted placements')
    for role in ('marker', 'target'):
        if metrics[role + '_goal_hits'] > metrics[role + '_goals_required']:
            raise ValueError('invalid CREATE subgoal count')
    for flag, step in (('goal_hit', 'goal_hit_step'), ('target_hit', 'target_hit_step'),
                       ('marker_goal_hits', 'marker_goal_step'), ('target_goal_hits', 'target_goal_step')):
        if bool(metrics[flag]) != (metrics[step] is not None):
            raise ValueError('CREATE event and step disagree')
        if metrics[flag] and metrics[step] == 0 and not (flag == 'target_hit' and instance['family'] == 'seesaw-hard'):
            raise ValueError('unexpected CREATE event at reset')
    if metrics['goal_hit'] and metrics['goal_hit_step'] != final['steps']:
        raise ValueError('CREATE must stop at the first goal')
    for name in ('goal_hit_step', 'target_hit_step', 'marker_goal_step', 'target_goal_step'):
        value = metrics.get(name)
        if value is not None and (type(value) is not int or not 0 <= value <= final['steps']):
            raise ValueError('invalid CREATE step marker: ' + name)
    if instance['require_chain_order']:
        expected_order = (metrics['marker_goal_step'] is not None
                          and metrics['target_goal_step'] is not None
                          and metrics['goal_hit_step'] is not None
                          and metrics['marker_goal_step'] <= metrics['target_goal_step']
                          <= metrics['goal_hit_step'])
        if metrics['chain_order_ok'] != bool(expected_order):
            raise ValueError('CREATE chain order disagrees with recorded event steps')
    elif not metrics['chain_order_ok']:
        raise ValueError('CREATE non-chain exam reports a chain-order failure')
    expected = int(metrics['goal_hit'] == 1
                   and (not instance['require_target_hit'] or (metrics['target_hit'] == 1
                        and (instance['family'] == 'seesaw-hard' or metrics['marker_hit_target'])))
                   and metrics['placed_tools'] >= instance['min_tools']
                   and metrics['invalid_actions'] == 0
                   and metrics['blocked_actions'] == 0
                   and metrics['marker_goal_hits'] >= instance['required_marker_goals']
                   and metrics['target_goal_hits'] >= instance['required_target_goals']
                   and metrics['chain_order_ok'])
    if success != expected:
        raise ValueError('CREATE success disagrees with the extra validators')
    if success == 1:
        if final['truncated']:
            raise ValueError('CREATE success with truncation')
        if not final['terminated'] and final['reason'] != 'policy_stop':
            raise ValueError('CREATE success without termination')
        if metrics['invalid_actions'] != 0 or metrics['blocked_actions'] != 0:
            raise ValueError('CREATE success with illegal tool placement')
        if metrics['goal_hit'] != 1:
            raise ValueError('CREATE success without the goal')
    if final['truncated'] and metrics['native_done']:
        raise ValueError('CREATE truncation with a native ending')
