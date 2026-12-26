"""Frozen exam layouts and the public wire format."""
import math
import re

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'billiards'
COMMIT = 'cd1a9ce98bef06f94bd6921e5aae059e50724ba3'
PAPERS = {'threecushion': 20, 'libre': 17, 'sagu': 17, 'snooker': 12}
FIELDS = {'engine_commit', 'layout'}
METRICS = {'exam_fraction'}
PROFILES = {'billiards-table-v1'}
REDUCERS = {('family_macro', '1.0.0')}
CAPABILITIES = {'images': False, 'action_mode': 'text', 'timing': 'action-stepped',
                'native_truncation': False}


def finite(values):
    return all(type(v) in (int, float) and math.isfinite(v) for v in values)


def validate(value):
    layout = value['layout']
    if set(layout) != {'paper', 'table_ft', 'balls', 'cue_ball', 'zones', 'no_pot', 'carom_ids'}:
        raise ValueError('invalid layout schema')
    paper = layout['paper']
    if paper not in PAPERS or value['family'] != paper:
        raise ValueError('invalid exam paper')
    number = re.fullmatch(rf'{paper}-q([0-9]{{2}})', value['env_id'])
    if number is None or not 1 <= int(number[1]) <= PAPERS[paper]:
        raise ValueError('invalid question number')
    if value['engine_commit'] != COMMIT or value['max_steps'] != 1 or value['capabilities'] != CAPABILITIES:
        raise ValueError('unsupported engine or single-shot protocol')
    question = int(number[1])
    table_ft = 12 if paper == 'snooker' and question <= 4 else 10
    safety = paper == 'snooker' and question in (8, 11)
    if value['seed'] != 0 or layout['table_ft'] != table_ft or layout['no_pot'] is not safety:
        raise ValueError('invalid table settings')
    balls = layout['balls']
    if len(balls) != {'threecushion': 3, 'libre': 3, 'sagu': 4, 'snooker': 22}[paper]:
        raise ValueError('unexpected native ball inventory')
    if any(len(pos) != 2 or not finite(pos) for pos in balls):
        raise ValueError('invalid table positions')
    if type(layout['cue_ball']) is not int or layout['cue_ball'] != 0:
        raise ValueError('invalid cue ball ID')
    if layout['carom_ids'] != ([2, 3] if paper == 'sagu' else []):
        raise ValueError('invalid carom targets')
    expected = {
        'libre': [[0, 1, 2]],
        'sagu': [[0, 2, 3]],
        'threecushion': [[2]] if question >= 19 else [],
        'snooker': {5: [], 11: [[0], [1]], 12: []}.get(question, [[0]]),
    }
    if [z['ids'] for z in layout['zones']] != expected[paper]:
        raise ValueError('unexpected scoring targets')
    for z in layout['zones']:
        if (set(z) != {'ids', 'x', 'y', 'rx', 'ry'} or any(type(i) is not int for i in z['ids'])
                or not finite([z['x'], z['y'], z['rx'], z['ry']])
                or min(z['rx'], z['ry']) <= 0):
            raise ValueError('invalid scoring zone')
