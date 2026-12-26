"""Reproduce exam.js points using trusted native stationary state and shot events."""
import math

BALL_RADIUS = 0.03275
PARTS = ('proximity_points', 'carom_points', 'pot_points', 'zone_points')


def inside(ball, zone):
    # Keep exam.js's order of operations, including at the inclusive boundary.
    dx, dy = ball['x'] - zone['x'], ball['y'] - zone['y']
    rx, ry = zone['rx'], zone['ry']
    return dx * dx / (rx * rx) + dy * dy / (ry * ry) <= 1


def score(layout, result):
    paper = layout['paper']
    zones = layout['zones']
    zone_max = sum(len(z['ids']) for z in zones)
    max_points = zone_max + (0 if paper == 'snooker' and layout['no_pot'] else 3)
    points = dict.fromkeys(PARTS, 0)
    if result is not None:
        events = result['events']
        native_balls = result['balls']
        if paper == 'threecushion':
            d = min((e['value'] for e in events if e['type'] == 'Proximity' and e['a'] == 0),
                    default=math.inf)
            points['proximity_points'] = sum(d <= n * BALL_RADIUS for n in (2, 3, 4))
        if paper in ('libre', 'sagu'):
            # The upstream exam treats ball 0 as the scoring cue in these papers.
            hits = {e['b'] if e['a'] == 0 else e['a'] for e in events
                    if e['type'] == 'Collision' and 0 in (e['a'], e['b'])}
            points['carom_points'] = 3 * int(
                (set(layout['carom_ids']) <= hits) if paper == 'sagu' else len(hits) >= 2
            )
        if paper not in ('threecushion', 'libre') and not layout['no_pot']:
            points['pot_points'] = 3 * sum(e['type'] == 'Pot' and e['a'] != 0 for e in events)
        for z in zones:
            points['zone_points'] += sum(
                b['id'] in z['ids'] and inside(b, z) for b in native_balls
            )
    raw = sum(points.values())
    return {**points, 'raw_points': raw, 'max_points': max_points,
            # Keep upstream overflow visible as raw points. The common metric is bounded.
            'exam_fraction': min(raw / max_points, 1.0), 'full_points': raw >= max_points}


def validate_shot(shot, layout):
    def number(value):
        return type(value) in (int, float) and math.isfinite(value)

    ticks = shot['ticks']
    if type(ticks) is not int or not 1 <= ticks <= 90 * 512:
        raise ValueError('invalid native shot duration')
    ids = range(len(layout['balls']))
    if len(shot['balls']) != len(ids):
        raise ValueError('unexpected final ball inventory')
    for i, ball in enumerate(shot['balls']):
        if (type(ball['id']) is not int or ball['id'] != i or type(ball['on_table']) is not bool
                or not number(ball['x']) or not number(ball['y'])):
            raise ValueError('invalid native ball state')
    events = shot['events']
    if not events or events[0]['type'] != 'Hit':
        raise ValueError('missing initial strike')
    for i, event in enumerate(events):
        kind, a, b = event['type'], event['a'], event['b']
        if (any(type(v) is not int or v not in ids for v in (a, b))
                or not number(event['value']) or not number(event['time_ms'])
                or not 0 <= event['time_ms'] <= ticks * 1000 / 512 + 1):
            raise ValueError('invalid native event')
        # A direct proximity hit may be stamped one ms after the collision.
        if (kind not in ('Hit', 'Cushion', 'Pot', 'Collision', 'Proximity')
                or (kind in ('Collision', 'Proximity')) != (a != b)
                or (kind == 'Hit' and (i or a != layout['cue_ball'] or event['time_ms'] != 0))
                or (kind == 'Proximity' and (layout['paper'] != 'threecushion' or a != 0 or event['value'] < 0))
                or (kind == 'Pot' and layout['paper'] != 'snooker')):
            raise ValueError('event inconsistent with native table')


def validate_metrics(final, instance):
    m = final['metrics']
    layout = instance['layout']
    evidence = m['shot']
    if final['steps'] not in (0, 1) or (evidence is None) != (final['steps'] == 0):
        raise ValueError('shot presence differs from official shot count')
    if (final['terminated'], final['truncated']) != (evidence is not None, False):
        raise ValueError('invalid single-shot termination')
    if evidence is not None:
        validate_shot(evidence, layout)
    expected = score(layout, evidence)
    if any(type(m[key]) is not type(val) or m[key] != val for key, val in expected.items()):
        raise ValueError('score differs from native evidence')
    if final['success'] != expected['full_points'] or final['return'] != expected['exam_fraction']:
        raise ValueError('inconsistent primary score')
