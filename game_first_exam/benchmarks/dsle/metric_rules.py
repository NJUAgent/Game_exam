"""Check DSLE completion scores against the trusted live verdict."""
import math

KILL_FAMILIES = ('asylum-kill', 'asylum-stock')
DAMAGE_TARGETS = {'asylum-25pct': 0.25}


def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid DSLE success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent DSLE completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native action count')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    fraction = metrics.get('boss_damage_fraction')
    if type(fraction) not in (int, float) or not math.isfinite(fraction) or not 0.0 <= fraction <= 1.0 + 1e-6:
        raise ValueError('invalid DSLE boss damage fraction')
    dead = metrics.get('player_dead')
    if type(dead) is not bool:
        raise ValueError('invalid DSLE player-dead flag')
    if instance['family'] in KILL_FAMILIES:
        if success and final['reason'] != 'native_terminated':
            raise ValueError('a DSLE kill requires the native boss-defeat ending')
        if success and metrics.get('terminated_reason') != 'boss_defeated':
            raise ValueError('boss kill without the native defeated flag')
    elif success:
        if fraction < DAMAGE_TARGETS[instance['family']] - 1e-9:
            raise ValueError('damage goal scored below the frozen threshold')
        if dead:
            raise ValueError('damage goal scored after the player died')
    if final['truncated'] and metrics.get('truncated_reason') != 'max_steps':
        raise ValueError('DSLE truncation without the native max-steps reason')
