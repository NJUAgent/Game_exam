"""Allow only compact, internally consistent results from the native evaluators."""
import math


def metrics(evaluation, instance):
    score = evaluation['score']
    if type(score) not in (float, int) or score not in (0, 1):
        raise ValueError('invalid native score')
    success = bool(score)
    if evaluation['success'] is not success or evaluation['reason'] != (
            'target_reached' if success else 'target_not_reached'):
        raise ValueError('missing or inconsistent native evaluation')
    if evaluation['champion'].lower() != instance['family']:
        raise ValueError('unexpected champion')
    elapsed = evaluation['execution_time_seconds']
    if type(elapsed) not in (float, int) or not math.isfinite(elapsed) or elapsed < 0:
        raise ValueError('invalid execution clock')
    if instance['capture_at_deadline'] and elapsed < instance['duration_s']:
        raise ValueError('premature scoring')
    field, goal = ('creep_score', 30) if instance['task_id'] == 1 else ('max_health', 2000)
    value = evaluation[field]
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (value >= goal) != success:
        raise ValueError('native evidence disagrees with verdict')
    if field == 'creep_score' and type(value) is not int:
        raise ValueError('invalid CS')
    summary = dict(total=1, achieved=int(success), not_achieved=int(not success), unknown=0)
    if evaluation['target_summary'] != summary:
        raise ValueError('inconsistent subgoals')
    return dict(native_score=score, native_success=success, **{field: value})


def compact(result):
    fields = ('score', 'success', 'reason', 'champion', 'execution_time_seconds',
              'creep_score', 'max_health', 'target_summary')
    return {k: result[k] for k in fields if k in result}
