"""Validate sealed minigame win evidence without importing the native engine."""
import math


def validate_metrics(final, instance):
    m = final['metrics']
    keys = {'success', 'task_score', 'native_return', 'native_tick', 'native_game_over',
            'winners', 'native_winning_score', 'controlled_player_ids', 'alive_player_ids', 'reward_history'}
    if set(m) != keys:
        raise ValueError('unexpected minigame metrics')
    roster = [1] if instance['family'] == 'race-to-center' else list(range(1, 9))
    if m['controlled_player_ids'] != roster:
        raise ValueError('invalid controlled roster')
    for key in ('winners', 'alive_player_ids'):
        values = m[key]
        if not isinstance(values, list) or len(set(values)) != len(values) or any(
                type(v) is not int or not 1 <= v <= 64 for v in values):
            raise ValueError('invalid native roster')
    if set(m['alive_player_ids']) - set(roster):
        raise ValueError('invalid alive roster')
    if type(m['native_tick']) is not int or m['native_tick'] != final['steps']:
        raise ValueError('tick/step mismatch')
    if type(m['native_game_over']) is not bool or (m['winners'] and not m['native_game_over']):
        raise ValueError('winner/game mismatch')
    win = bool(set(m['winners']) & set(roster))
    if type(m['success']) is not int or m['success'] != int(win) or final['success'] != win:
        raise ValueError('native win mismatch')
    if type(m['task_score']) not in (int, float) or m['task_score'] != float(win):
        raise ValueError('score mismatch')
    rewards = m['reward_history']
    if not isinstance(rewards, list) or len(rewards) != final['steps'] or any(
            type(v) not in (int, float) or not math.isfinite(v) for v in rewards):
        raise ValueError('invalid native rewards')
    if type(m['native_return']) not in (int, float) or not math.isfinite(m['native_return']) or not math.isclose(
            sum(rewards), final['return'], abs_tol=1e-9) or m['native_return'] != final['return']:
        raise ValueError('return mismatch')
    score = m['native_winning_score']
    if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError('invalid native winning score')
    ended = m['native_game_over'] or not m['alive_player_ids']
    truncated = ended and final['steps'] >= 1024 and not m['winners'] and bool(m['alive_player_ids'])
    if final['terminated'] != (ended and not truncated) or final['truncated'] != truncated:
        raise ValueError('termination mismatch')
