"""Evaluate a single CE design against the frozen level."""
import schem
from schem.components import REACTOR_TYPES, Reactor, Position


def public(value):
    if isinstance(value, dict):
        return {k: public(v) for k, v in value.items() if k not in ('random-seed', 'seed')}
    if isinstance(value, list):
        return [public(v) for v in value]
    return value


def blank(title):
    return schem.Solution(None, level=schem.levels[title])


def describe(title):
    s = blank(title)
    level = public(s.level.dict)
    types = set(level.get('allowed-reactor-types', ()))
    if level['type'].startswith('production'):
        types.update(t for t in REACTOR_TYPES if level.get('has-' + t.split('-')[1]))
    examples = {t: Reactor({}, _type=t, posn=Position(0, 0)).export_str()
                for t in sorted(types) if t in REACTOR_TYPES}
    return dict(level=level, template=s.export_str(), reactor_templates=examples,
                obstacles=sorted(schem.terrains.get(level.get('terrain', title), {}).get('obstructed', [])),
                buildings=[dict(type=c.type, origin=list(c.posn), size=list(c.dimensions),
                                export=c.export_str()) for c in s.components],
                targets=[o.target_count for o in s.outputs])


def load(title, text):
    lines = text.strip().splitlines()
    if len(text.encode()) > 65536 or len(lines) < 2 or not text.startswith('SOLUTION:'):
        raise ValueError('Expected one CE export up to 64 KiB')
    if any(not line.startswith(('COMPONENT:', 'MEMBER:', 'PIPE:', 'ANNOTATION:')) for line in lines[1:]):
        raise ValueError('Expected one design with component records')
    try:
        name = schem.Solution.parse_metadata(lines[0])[0]
    except Exception as exc:
        raise ValueError('Malformed CE header') from exc
    if name != title:
        raise ValueError('Wrong puzzle')
    # Discard all self-reported metadata, including the expected score.
    lines[0] = blank(title).export_str().splitlines()[0]
    return schem.Solution('\n'.join(lines), level=schem.levels[title])


def simulate(title, text):
    try:
        sim = load(title, text)
    except (ValueError, AssertionError, IndexError, KeyError, schem.SolutionImportError) as exc:
        return dict(status='invalid', error=str(exc)[:300])
    result = sim.evaluate(check_precog=True, max_cycles=25000000)
    if result.get('error') or result.get('precog') is not False:
        exc = result.get('error')
        return dict(status='failed', cycle=sim.cycle,
                    error=(type(exc).__name__ + ': ' + str(exc) if exc else
                           result.get('precog_explanation', 'Inconclusive precognition check'))[:400],
                    outputs=[o.current_count for o in sim.outputs])
    return dict(status='solved', score=[result[k] for k in ('cycles', 'reactors', 'symbols')])
