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
    if metrics['native_return'] != final['return'] or metrics['native_return'] != 0:
        raise ValueError('inconsistent native return')
    # A final, unpaired slot-0 submission does not advance the native game.
    steps = metrics.get('native_steps')
    if type(steps) is not int or steps != final['steps'] // 2 or steps < played:
        raise ValueError('invalid native action count')
    # Showdown outcomes are authoritative even when the wrapper labels an
    # ending as a truncation. A draw contributes no win.
    results = metrics.get('battle_results')
    if not isinstance(results, list) or len(results) != played:
        raise ValueError('missing VGC battle results')
    previous = counted = 0
    for row in results:
        if (not isinstance(row, dict) or type(row.get('end_step')) is not int
                or not previous < row['end_step'] <= steps
                or row.get('outcome') not in ('win', 'loss', 'draw')
                or type(row.get('truncated')) is not bool):
            raise ValueError('invalid VGC battle result')
        draft = row.get('team_order')
        if (not isinstance(draft, list) or len(draft) != 4
                or not all(type(i) is int and 1 <= i <= 6 for i in draft)
                or len(set(draft)) != 4 or row['end_step'] - previous < 2):
            raise ValueError('invalid VGC team selection')
        previous = row['end_step']
        counted += int(row['outcome'] == 'win')
    if counted != wins:
        raise ValueError('VGC wins disagree with native outcomes')
    if played == total and (previous != steps or results[-1]['truncated'] != final['truncated']):
        raise ValueError('inconsistent last VGC battle')
