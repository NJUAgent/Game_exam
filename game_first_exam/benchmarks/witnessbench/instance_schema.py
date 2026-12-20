"""Trusted WitnessBench configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'witnessbench'
FIELDS = {'game_id', 'engine_versions'}
METRICS = {'levels_completed', 'win_levels', 'won', 'steps', 'map_score', 'map_results'}
PROFILES = {'board-text-v1'}
REDUCERS = {('family_macro', '1.0.0')}

CASES = {
    'tw08': 'tw', 'tw11': 'tw', 'tw12': 'tw', 'tw13': 'tw',
    'fv01': 'fv', 'fv02': 'fv', 'fv03': 'fv', 'fv04': 'fv',
}

SERIES = {
    "tw08-tw11": ("tw", 116),
    "fv04-fv02": ("fv", 204),
    "tw13-tw12": ("tw", 203),
    "fv03-fv01": ("fv", 241),
    "tw12-fv03-tw08": ("tw", 267),
    "fv01-tw13-fv04": ("fv", 257),
}

PLANNING = {
    f"{a}-{b}": (a[:2], 3000)
    for tw in ("tw12", "tw13")
    for fv in ("fv03", "fv04")
    for a, b in ((tw, fv), (fv, tw))
}
SERIES.update(PLANNING)


def validate(value):
    validate_engine_versions(value['engine_versions'], {
        'arcengine': '0.9.3', 'numpy': '2.5.5', 'pyyaml': '6.0.4', 'Pillow': '13.0.0',
    })
    if value["game_id"] in PLANNING or value["game_id"] in {"tw08-tw11", "fv01-fv02"} and value["max_steps"] == 3000:
        game = value["game_id"]
        if (game not in PLANNING and game not in {"tw08-tw11", "fv01-fv02"}
                or value["max_steps"] != 3000 or value["family"] != game[:2]):
            raise ValueError("invalid ten-map exam")
        return
    if value['game_id'] in SERIES:
        if (value['family'], value['max_steps']) != SERIES[value['game_id']]:
            raise ValueError('incorrect WitnessBench series or step limit')
        return
    if value['game_id'] not in CASES or value['family'] != CASES[value['game_id']]:
        raise ValueError('unknown WitnessBench game')
