"""Check PokeRL completion scores and the extra story/win validators."""
def validate_metrics(final, instance):
    metrics = final['metrics']
    success = metrics.get('success')
    if type(success) is not int or success not in (0, 1):
        raise ValueError('invalid PokeRL success flag')
    if final['success'] != bool(success):
        raise ValueError('inconsistent success flag')
    score = metrics.get('completion_score')
    if type(score) is not int or score != 100 * success:
        raise ValueError('inconsistent PokeRL completion score')
    if type(metrics.get('native_steps')) is not int or metrics['native_steps'] != final['steps']:
        raise ValueError('inconsistent native step count')
    if metrics.get('native_max_steps') != instance['native_max_steps']:
        raise ValueError('inconsistent native step limit')
    if not 0 <= metrics['native_steps'] <= instance['native_max_steps']:
        raise ValueError('PokeRL step count outside the budget')
    if type(metrics.get('native_return')) not in (int, float) or metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native return')
    if type(metrics.get('in_battle')) is not bool or type(metrics.get('battle_seen')) is not bool:
        raise ValueError('invalid PokeRL battle flags')
    if type(metrics.get('native_done')) is not bool:
        raise ValueError('invalid PokeRL native-done flag')
    if metrics['native_done'] != bool(final['terminated']):
        raise ValueError('inconsistent PokeRL native-done flag')
    family = instance['family']
    if family in ('rival-battle', 'story-run', 'starter-sweep'):
        for name in ('rival_battle_seen', 'rival_battle_won'):
            if type(metrics.get(name)) is not bool:
                raise ValueError('invalid rival battle flag')
        hp = metrics.get('battle_hp_at_end')
        if metrics['rival_battle_won'] and not (
                metrics['battle_seen'] and metrics['rival_battle_seen'] and not metrics['in_battle']
                and type(hp) is int and hp > 0 and metrics.get('map_id') not in (37, 38)):
            raise ValueError('missing evidence of a rival victory')
    if family == 'house-exit':
        if success != int(metrics.get('map_id') == 0 and final['terminated']):
            raise ValueError('inconsistent house exit')
    elif family == 'rival-battle':
        if success != int(metrics['rival_battle_won'] and final['terminated']):
            raise ValueError('inconsistent rival battle result')
    elif family == 'reach-viridian':
        for name in ('visited_route1', 'reached_viridian', 'party_alive'):
            if type(metrics.get(name)) is not bool:
                raise ValueError('invalid PokeRL reach-viridian flag: ' + name)
        expected = int(metrics.get('start_map_id') == 0 and metrics.get('map_id') == 1
                       and metrics['visited_route1'] and metrics['reached_viridian']
                       and metrics['party_alive'] and final['terminated'] and not final['truncated'])
        if success != expected:
            raise ValueError('PokeRL reach-viridian validator disagrees with the success flag')
        if success and (metrics.get('start_map_id') != 0 or metrics.get('map_id') != 1
                        or not metrics['visited_route1'] or not metrics['party_alive']):
            raise ValueError('reach-viridian scored without crossing Route 1 to Viridian City alive')
    elif family in ('story-run', 'starter-sweep'):
        for name in ('story_complete', 'visited_outside', 'visited_lab'):
            if type(metrics.get(name)) is not bool:
                raise ValueError('invalid PokeRL story flag: ' + name)
        starter = metrics.get('starter')
        if starter is not None and starter not in ('Bulbasaur', 'Charmander', 'Squirtle'):
            raise ValueError('invalid PokeRL starter species')
        for name in ('runs_played', 'runs_total', 'runs_complete', 'starters_mask', 'per_run_steps'):
            if type(metrics.get(name)) is not int:
                raise ValueError('invalid PokeRL run counter: ' + name)
        if metrics['runs_total'] != instance['runs'] or metrics['per_run_steps'] != instance['per_run_steps']:
            raise ValueError('PokeRL run plan disagrees with the instance')
        if not 0 <= metrics['runs_complete'] <= metrics['runs_played'] <= instance['runs']:
            raise ValueError('invalid PokeRL run counters')
        if metrics['starters_mask'] < 0 or metrics['starters_mask'] > 7:
            raise ValueError('invalid PokeRL starter mask')
        if family == 'story-run':
            expected = int(metrics['runs_played'] == 1 and metrics['runs_complete'] == 1
                           and metrics['story_complete'] and starter in ('Bulbasaur', 'Charmander', 'Squirtle')
                           and metrics['starters_mask'] == {'Bulbasaur': 1, 'Charmander': 2, 'Squirtle': 4}[starter]
                           and metrics['visited_outside'] and metrics['visited_lab'] and metrics['rival_battle_won'])
        else:
            expected = int(metrics['runs_played'] == instance['runs'] and metrics['runs_complete'] == instance['runs']
                           and metrics['story_complete'] and metrics['visited_outside'] and metrics['visited_lab']
                           and metrics['rival_battle_won'] and metrics['starters_mask'] == 7
                           and starter in ('Bulbasaur', 'Charmander', 'Squirtle'))
        if success != expected:
            raise ValueError('PokeRL story validator disagrees with the success flag')
        if success and not final['terminated']:
            raise ValueError('PokeRL story success without the objective ending')
    if final['truncated'] and success:
        raise ValueError('PokeRL truncation with a success')
