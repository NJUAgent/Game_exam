"""Check VGC win/loss evidence against the trusted live verdict."""
import math


def validate_metrics(final, instance):
    metrics = final['metrics']
    total = instance['games_per_episode']
    played = metrics.get('games_played')
    wins = metrics.get('wins')
    if type(played) is not int or type(wins) is not int or not 0 <= wins <= played <= total:
        raise ValueError('invalid VGC battle counts')
    if (bool(final['terminated'] or final['truncated']) != (played == total)
            or final['terminated'] and final['truncated']
            or played == total and final['steps'] % 2):
        raise ValueError('inconsistent series termination')
    # Stopping early leaves the remaining games worth zero.
    rate = wins / total
    win = metrics.get('win')
    if type(win) not in (int, float) or win != rate or final['success'] != (rate >= 0.5):
        raise ValueError('inconsistent VGC win rate or success')
    score = metrics.get('completion_score')
    if type(score) not in (int, float) or score != 100 * rate:
        raise ValueError('inconsistent completion score')
    if type(metrics.get('native_return')) not in (int, float) or not math.isfinite(metrics['native_return']):
        raise ValueError('invalid native return')
    if metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    # A final, unpaired slot-0 submission does not advance the native game.
    steps = metrics.get('native_steps')
    if type(steps) is not int or steps != final['steps'] // 2 or steps < played:
        raise ValueError('invalid native action count')
