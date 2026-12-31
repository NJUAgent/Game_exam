"""Validate each native hand, match completion and paper scoring separately."""
import math


def validate_metrics(final, instance):
    m = final['metrics']
    if m['hands_required'] != instance['hands'] or m['game'] != instance['env_id'] or m['role'] != instance['controlled_role']:
        raise ValueError('match configuration mismatch')
    count = m['hands_completed']
    if type(count) is not int or not 0 <= count <= instance['hands']:
        raise ValueError('invalid completed hand count')
    if type(m['match_complete']) is not bool or m['match_complete'] != (count == instance['hands']):
        raise ValueError('inconsistent match completion')
    if final['success'] != m['match_complete'] or final['terminated'] != m['match_complete'] or final['truncated']:
        raise ValueError('inconsistent match outcome flags')
    if type(m['controlled_decisions']) is not int or final['steps'] != m['controlled_decisions']:
        raise ValueError('inconsistent decision count')
    results = m['hand_results']
    if not isinstance(results, list) or len(results) != count:
        raise ValueError('missing native hand records')
    total = score = steps = wins = 0
    for i, hand in enumerate(results, 1):
        keys = {'hand', 'native_payoff', 'native_score', 'won', 'native_steps'}
        extended = instance['env_id'] not in {'uno', 'doudizhu'}
        if extended:
            keys |= {'native_payoffs', 'controlled_player'}
        if set(hand) != keys or type(hand['hand']) is not int or hand['hand'] != i:
            raise ValueError('invalid hand identity')
        payoff = hand['native_payoff']
        unit = 2 if instance['env_id'] == 'doudizhu' and instance['controlled_role'] == 'landlord' else 1
        if type(payoff) not in (int, float) or not math.isfinite(payoff):
            raise ValueError('invalid native payoff')
        if extended:
            vector, seat = hand['native_payoffs'], hand['controlled_player']
            if type(seat) is not int or seat != 0:
                raise ValueError('invalid controlled seat')
            if not isinstance(vector, list) or len(vector) != 2 or any(type(p) not in (int, float) or not math.isfinite(p) for p in vector) or vector[seat] != payoff:
                raise ValueError('invalid native payoff vector')
            if instance['env_id'] == 'gin-rummy':
                if any(not (-1 <= p <= 0 or p in (0.2, 1)) for p in vector):
                    raise ValueError('invalid gin/deadwood payoff')
            elif not math.isclose(sum(vector), 0, abs_tol=1e-9):
                raise ValueError('poker payoffs must be zero-sum')
        elif payoff not in (-unit, unit):
            raise ValueError('invalid native payoff')
        if type(hand['won']) is not bool or hand['won'] != (payoff > 0):
            raise ValueError('inconsistent hand win')
        expected = float(payoff > 0) if instance['env_id'] == 'doudizhu' else payoff
        if type(hand['native_score']) not in (int, float) or hand['native_score'] != expected:
            raise ValueError('native score mismatch')
        if type(hand['native_steps']) is not int or hand['native_steps'] < 1:
            raise ValueError('invalid native hand steps')
        total += payoff
        score += expected
        wins += int(payoff > 0)
        steps += hand['native_steps']
    expected = score/count if m['match_complete'] else 0.0
    if type(m['native_score']) not in (int, float) or not math.isclose(m['native_score'], expected):
        raise ValueError('inconsistent native match score')
    if m['wins'] != wins or type(m['wins']) is not int or m['completed_native_steps'] != steps:
        raise ValueError('inconsistent native match counters')
    if not math.isclose(m['native_return'], total, abs_tol=1e-9) or not math.isclose(final['return'], total, abs_tol=1e-9):
        raise ValueError('inconsistent native match return')
