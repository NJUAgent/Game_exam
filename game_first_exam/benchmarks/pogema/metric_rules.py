"""Independently verify the trusted arrival ledger before grading."""
import hashlib
import json
import re


def validate_batch(final, instance):
    m = final['metrics']
    rows = m['episodes']
    n = instance['num_agents']
    sha = m['policy_sha256']
    if sha is not None and not re.fullmatch(r'[0-9a-f]{64}', sha):
        raise ValueError('invalid sealed source digest')
    if len(rows) != 10 or [r['index'] for r in rows] != list(range(1,11)):
        raise ValueError('incomplete formal batch')
    frozen = [{k:r[k] for k in ('seed','initial','layout')} for r in rows]
    encoded = json.dumps(frozen, sort_keys=True, separators=(',',':')).encode()
    if hashlib.sha256(encoded).hexdigest() != instance['initial_state_sha256']:
        raise ValueError('formal holdout commitment mismatch')
    if any(len({r[k] for r in rows}) != 10 for k in ('seed','initial','layout')):
        raise ValueError('duplicate formal instance')
    for r in rows:
        steps, arrivals = r['steps'], r['arrival_steps']
        if type(steps) is not int or not 0 <= steps <= 64 or len(arrivals) != n:
            raise ValueError('invalid formal trajectory')
        if any(t is not None and (type(t) is not int or not 1 <= t <= steps) for t in arrivals):
            raise ValueError('invalid formal arrival')
        count = sum(t is not None for t in arrivals)
        failed = r['failed']
        if type(failed) is not bool or r['policy_sha256'] != sha or r['arrived'] != count:
            raise ValueError('inconsistent policy or arrivals')
        if sha is None and (not failed or steps):
            raise ValueError('missing submission cannot execute')
        if failed:
            if r['native'] is not None or steps >= 64 or count == n:
                raise ValueError('unexpected native completion')
        else:
            native = dict(ISR=count/n, CSR=float(count==n),
                          ep_length=sum(64 if t is None else t for t in arrivals)/n)
            if (count != n and steps != 64) or (count == n and steps != max(arrivals)) or native != r['native']:
                raise ValueError('native metrics disagree with formal trajectory')
        if (r['ISR'],r['CSR']) != ((0,0) if failed else (count/n,int(count==n))):
            raise ValueError('incorrect episode grade')
    if (m['ISR'],m['CSR']) != (sum(r['ISR'] for r in rows)/10,sum(r['CSR'] for r in rows)/10):
        raise ValueError('incorrect batch mean')
    if (final['steps'],final['return'],final['success']) != (
            sum(r['steps'] for r in rows),sum(r['arrived'] for r in rows),m['CSR']==1):
        raise ValueError('inconsistent batch totals')


def validate_metrics(final, instance):
    if instance['family'] in ('practice16','practice32'):
        return validate_batch(final, instance)
    m = final['metrics']
    arrivals = m['arrival_steps']
    n, steps = instance['num_agents'], final['steps']
    if len(arrivals) != n or any(t is not None and (type(t) is not int or not 1 <= t <= steps) for t in arrivals):
        raise ValueError('invalid arrival events')
    count = sum(t is not None for t in arrivals)
    if (final['return'] != count or m['ISR'] != count / n or m['CSR'] != float(count == n)
            or final['success'] != (count == n) or final['terminated'] != (count == n)
            or steps > 64 or final['truncated'] != (steps == 64)):
        raise ValueError('inconsistent native rewards, flags or arrival scores')
    expected = None
    if final['terminated'] or final['truncated']:
        expected = {'ISR': count / n, 'CSR': float(count == n),
                    'ep_length': sum(t if t is not None else steps for t in arrivals) / n}
    if m['native'] != expected:
        raise ValueError('upstream metrics disagree with independent arrival ledger')
    if m['policy_failed'] and final['reason'] != 'agent_finished':
        raise ValueError('inconsistent policy failure')
