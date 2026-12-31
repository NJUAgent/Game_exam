"""Verify native per-seat evidence independently of the simulator dependencies."""
import math


def validate_metrics(final, instance):
    m = final['metrics']
    keys = {'success', 'task_score', 'native_return', 'native_tick', 'native_done',
            'alive', 'task_completed', 'max_progress', 'reward_history'}
    if set(m) != keys:
        raise ValueError('unexpected Neural MMO metrics')
    for key in ('native_done', 'alive', 'task_completed'):
        if type(m[key]) is not bool:
            raise ValueError('invalid native flag')
    if type(m['native_tick']) is not int or m['native_tick'] != final['steps']:
        raise ValueError('tick/decision mismatch')
    if m['native_done'] != final['terminated'] or final['truncated']:
        raise ValueError('native done mismatch')
    if m['native_done'] != (not m['alive'] or final['steps'] == 128):
        raise ValueError('death/horizon mismatch')
    rewards = m['reward_history']
    if not isinstance(rewards, list) or len(rewards) != final['steps'] or any(
            type(v) not in (float, int) or not math.isfinite(v) or not -1 <= v <= 1 for v in rewards):
        raise ValueError('invalid native rewards')
    if type(m['native_return']) not in (int, float) or not math.isfinite(m['native_return']) or not math.isclose(
            sum(rewards), final['return'], abs_tol=1e-9) or m['native_return'] != final['return']:
        raise ValueError('native return mismatch')
    progress = m['max_progress']
    if type(progress) not in (float, int) or not math.isfinite(progress) or not 0 <= progress <= 1:
        raise ValueError('invalid native progress')
    if m['task_completed'] != (progress == 1):
        raise ValueError('native task completion mismatch')
    if instance['family'] == 'survival':
        expected_rewards = [1.0] * final['steps']
        if not m['alive'] and expected_rewards:
            expected_rewards[-1] = -1.0
        if rewards != expected_rewards:
            raise ValueError('invalid StayAlive rewards')
        score = max(0, final['return']) / 128
        success = m['alive'] and final['steps'] == 128
    else:
        score = progress
        success = m['task_completed']
    if type(m['task_score']) not in (float, int) or not math.isfinite(m['task_score']) or m['task_score'] != score:
        raise ValueError('native score mismatch')
    if type(m['success']) is not int or m['success'] != int(success) or final['success'] != success:
        raise ValueError('native success mismatch')
