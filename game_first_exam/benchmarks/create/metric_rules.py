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
    for name in ('placed_tools', 'marker_goal_hits', 'target_goal_hits',
                 'invalid_actions', 'blocked_actions'):
        if type(metrics.get(name)) is not int or metrics[name] < 0:
            raise ValueError('invalid CREATE count: ' + name)
    for name in ('marker_hit_target', 'chain_order_ok', 'native_done'):
        if type(metrics.get(name)) is not bool:
            raise ValueError('invalid CREATE flag: ' + name)
    if (metrics['native_done'] != final['terminated'] or final['truncated']
            or (final['reason'] == 'native_terminated') != metrics['native_done']
            or final['reason'] not in {'native_terminated', 'agent_finished', 'time_limit'}
            or (final['steps'] == instance['native_max_steps'] and not metrics['native_done'])):
        raise ValueError('CREATE native ending disagrees with the final record')
    if sum(metrics[key] for key in ('placed_tools', 'invalid_actions', 'blocked_actions')) > final['steps']:
        raise ValueError('CREATE tool counts exceed accepted actions')

    # Seesaw starts with target tracking enabled and has an optional target
    # subgoal. Chain alone checks both secondary goals as scoring conditions.
    family = instance['family']
    if metrics['marker_goal_hits'] > int(family == 'chain-expert'):
        raise ValueError('invalid CREATE marker subgoal count')
    if metrics['target_goal_hits'] > int(family in {'chain-expert', 'seesaw-hard'}):
        raise ValueError('invalid CREATE target subgoal count')
    for flag, step in (('goal_hit', 'goal_hit_step'), ('target_hit', 'target_hit_step'),
                       ('marker_goal_hits', 'marker_goal_step'), ('target_goal_hits', 'target_goal_step')):
        value = metrics.get(step)
        if step not in metrics or bool(metrics[flag]) != (value is not None):
            raise ValueError('CREATE event and step disagree')
        if flag == 'target_hit' and family == 'seesaw-hard':
            if type(value) is not int or value != 0:
                raise ValueError('Seesaw must start with target tracking enabled')
        elif value is not None and (type(value) is not int or not 1 <= value <= final['steps']):
            raise ValueError('invalid CREATE step marker: ' + step)
    if metrics['goal_hit'] and (not metrics['target_hit']
                                or metrics['target_hit_step'] > metrics['goal_hit_step']):
        raise ValueError('native goal precedes target activation')
    ordered = (not instance['require_chain_order'] or
               (metrics['marker_goal_step'] is not None and metrics['target_goal_step'] is not None
                and metrics['goal_hit_step'] is not None
                and metrics['marker_goal_step'] <= metrics['target_goal_step'] <= metrics['goal_hit_step']))
    if metrics['chain_order_ok'] != ordered:
        raise ValueError('CREATE chain order disagrees with recorded event steps')
    if success != int(metrics['goal_hit'] and ordered):
        raise ValueError('CREATE success disagrees with native goal and Chain order')
