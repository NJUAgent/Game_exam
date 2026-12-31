"""Check native victory and explicitly derived paper progress, never fake reward."""
import math


def validate_metrics(final, instance):
    m = final['metrics']
    for key in ('success', 'win_score'):
        if type(m[key]) is not int or m[key] not in (0, 1):
            raise ValueError('invalid STS2 win score')
    if type(m['native_over']) is not bool or type(m['native_victory']) is not bool:
        raise ValueError('invalid native STS2 flags')
    if final['terminated'] != m['native_over'] or final['truncated']:
        raise ValueError('inconsistent native STS2 ending')
    if type(m['controlled_decisions']) is not int or m['controlled_decisions'] != final['steps']:
        raise ValueError('inconsistent controlled decisions')
    if type(m['floor']) is not int or m['floor'] < 0:
        raise ValueError('invalid native floor')
    if (m['experiment_condition'] != instance['experiment_condition'] or m['character'] != instance['character'] or type(m['ascension']) is not int
            or m['ascension'] != instance['ascension']
            or m['native_run_id_sha256'] != instance['native_run_id_sha256']):
        raise ValueError('native STS2 run binding mismatch')
    if type(m['native_return']) not in (int, float) or m['native_return'] != 0 or final['return'] != 0:
        raise ValueError('the native HTTP API does not provide an RL reward')
    expected = bool(m['native_over'] and m['native_victory'])
    if (m['native_victory'] and not m['native_over'] or final['success'] != expected
            or m['success'] != int(expected) or m['win_score'] != int(expected)):
        raise ValueError('inconsistent native victory')
    if not m['native_over']:
        if m['paper_score'] is not None:
            raise ValueError('unfinished runs do not supply a paper terminal score')
    else:
        bosses = 0 if m['floor'] < 18 else 1 if m['floor'] < 34 else 2
        score = 100.0 if expected else m['floor'] + (52 / 3) * bosses
        if (type(m['paper_score']) not in (int, float) or not math.isfinite(m['paper_score'])
                or not math.isclose(m['paper_score'], score)):
            raise ValueError('inconsistent derived paper score')
