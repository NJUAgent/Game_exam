"""Independent offline verification of trusted external realtime evidence."""
import json
from pathlib import Path
from instance_schema import canonical, digest, validate
from metric_rules import metrics


def grade(final, instance):
    validate(instance)
    if (final['instance_sha256'] != digest(instance) or final['finalized'] is not True
            or final['result_valid'] is not True or final['error_category'] is not None):
        raise ValueError('invalid evidence')
    steps = final['steps']
    if type(steps) is not int or not 0 <= steps <= instance['max_steps']:
        raise ValueError('invalid step count')
    result = final['evaluation']
    native = metrics(result, instance)
    if (canonical(native) != canonical(final['metrics']) or final['success'] is not result['success']
            or final['reason'] != result['reason'] or final['elapsed_seconds'] != result['execution_time_seconds']):
        raise ValueError('inconsistent native evidence')
    return dict(success=float(result['success']), steps=steps, primary_score=result['score'],
                primary_metric=instance['metric_spec']['primary'], native_metrics=native,
                infra_error=0, sim_error=0, result_valid=True, graded_by_live=1,
                execution_mode='realtime', realtime=1, reason=result['reason'],
                **{'return': result['score']})


if __name__ == '__main__':
    out = Path('/logs/verifier')
    try:
        result = grade(json.loads(Path('/data/final.json').read_text()),
                       json.loads(Path('/tests/instance.json').read_text()))
    except Exception:
        result = dict(success=0.0, infra_error=1, result_valid=False, error_category='environment')
    (out / 'metrics.json').write_bytes(canonical(result))
    (out / 'reward.json').write_bytes(canonical({k: v for k, v in result.items() if isinstance(v, (int, float))}))
    if result['infra_error']:
        raise SystemExit('missing or invalid evidence')
    (out / 'reward.txt').write_text(str(result['success']) + '\n')
