"""Run in the vs-random sim against a loopback Showdown, with no external network."""
import json
from pathlib import Path

import numpy as np
from adapter import Adapter


def check():
    game = Adapter(json.loads(Path('/srv/instance.json').read_bytes()))
    wrapped = game.env
    # The wrapper's policy does not install its team on the second client.
    # Compare each actual Showdown side with its own frozen roster, including forms.
    if game.instance['team_source'] == 'fixed':
        from poke_env.battle import Pokemon
        from poke_env.teambuilder import ConstantTeambuilder

        for side, field in ((wrapped.env.battle1, 'team1'), (wrapped.env.battle2, 'team2')):
            builder = ConstantTeambuilder(game.instance[field])
            expected = [Pokemon(gen=9, teambuilder=mon).species for mon in builder.team]
            assert [p.species for p in side.team.values()] == expected
            assert len(side.team) == len(side.opponent_team) == 6
        assert game._legal_actions() == [1, 2, 3, 4, 5, 6]
    native_step = wrapped.step
    results = []

    def observe_native(joint):
        if wrapped.env.agent1_to_move:
            game._DoublesEnv.action_to_order(joint, wrapped.env.battle1, strict=True)
        result = native_step(joint)
        results.append((0.0 if result[1] is None else result[1], *result[2:4]))
        return result

    wrapped.step = observe_native
    switches = 0
    try:
        while not game.ended and game.steps < 100:
            for slot in (0, 1):
                before = game.observe()
                state = before['observation']
                battle = wrapped.env.battle1
                assert state['turn'] == battle.turn and state['slot'] == slot
                if game.steps < 2:
                    assert battle.teampreview
                    assert state['phase'] == ('select_leads' if not game.steps else 'select_reserves')
                    assert len(state['team_order']) == 2 * game.steps
                else:
                    assert len(set(state['team_order'])) == 4 and not battle.teampreview
                for p, entry in zip(battle.active_pokemon, state['active']):
                    if p is not None:
                        assert entry['hp_fraction'] == round(float(p.current_hp_fraction), 4)
                legal = [int(order.split(':')[0]) for order in state['available_actions']]
                assert legal, (game.steps, slot, battle.wait, battle.force_switch)
                first = state['pending']
                if slot and 1 <= first <= 6:
                    assert first not in legal
                    try:
                        game.step(str(first))
                    except ValueError:
                        assert before == game.observe() and len(results) == game.steps
                        switches += int(not battle.teampreview)
                    else:
                        raise AssertionError('duplicate switch was accepted')
                choices = [i for i in legal if 1 <= i <= 6 and game.steps < 15]
                index = (choices or [i for i in legal if i >= 7] or legal)[0]
                transition = game.step(str(index))
                if slot == 0:
                    assert transition.reward == 0 and game.steps == len(results)
                else:
                    assert results[-1] == (transition.reward, transition.terminated, transition.truncated)
                    assert game.steps == len(results)
        assert switches and game.ended
        assert game.success() == bool(wrapped.env.battle1.won)
        np.testing.assert_allclose(game.return_, sum(r[0] for r in results))
        result = game._results[0]
        assert result['end_step'] == len(results)
        assert result['outcome'] == ('win' if game.battle.won else 'loss' if game.battle.lost else 'draw')
        print('decisions', game.steps, 'duplicate rejections', switches, 'return', game.return_,
              'won', game.success(), 'end', results[-1])
    finally:
        game.close()


if __name__ == '__main__':
    check()
