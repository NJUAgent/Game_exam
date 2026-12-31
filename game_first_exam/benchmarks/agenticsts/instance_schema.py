"""Preinitialized native-run contract; no game imports or fabricated frozen run."""
import re

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'agenticsts'
FIELDS = {'upstream_commit', 'game_version', 'mod_version', 'native_protocol',
          'state_version', 'character', 'ascension', 'native_run_id_sha256', 'initialization', 'experiment_condition', 'context_sha256'}
METRICS = {'win_score'}
PROFILES = {'native-structured-v1'}
REDUCERS = {('family_macro', '1.0.0')}
RECORD_PUBLIC_OBSERVATIONS = True
COMMIT = 'e93a7b166b0c4b8721bd802d1e9d6731eecbffcf'


def validate(value):
    conditions = {'baseline-strict', 'prompt-only', 'mode-a', 'mode-b-frozen', 'full-frozen'}
    if value['experiment_condition'] not in conditions:
        raise ValueError('unsupported migrated ablation condition')
    digests = value['context_sha256']
    expected = set() if value['experiment_condition'] in {'baseline-strict', 'prompt-only'} else {'skills-hand.json', 'skills-filled.json', 'memory-frozen.json'}
    if (not isinstance(digests, dict) or set(digests) != expected
            or any(not isinstance(v, str) or not re.fullmatch('[0-9a-f]{64}', v) for v in digests.values())):
        raise ValueError('invalid frozen reference context digests')
    if value['env_id'] != 'SlayTheSpire2' or value['family'] != 'silent-a0':
        raise ValueError('unsupported AgenticSTS environment/family')
    if value['upstream_commit'] != COMMIT:
        raise ValueError('unsupported AgenticSTS source contract')
    if value['game_version'] not in {'0.111.1', 'v0.111.1'}:
        raise ValueError('unsupported STS2 game version; verify a new native profile first')
    if (value['mod_version'] != '0.5.5-gameexam.3' or value['native_protocol'] != '2026-04-06-v1'
            or type(value['state_version']) is not int or value['state_version'] != 10):
        raise ValueError('unsupported native mod protocol')
    if (value['character'] != 'SILENT' or type(value['ascension']) is not int
            or value['ascension'] != 0):
        raise ValueError('only Silent/A0 is covered by this contract')
    if value['initialization'] != 'preinitialized-native-run' or type(value['seed']) is not int or value['seed'] != 0:
        raise ValueError('this bridge attaches to one trusted preinitialized run; it cannot set a seed')
    if (not isinstance(value['native_run_id_sha256'], str)
            or not re.fullmatch('[0-9a-f]{64}', value['native_run_id_sha256'])):
        raise ValueError('a trusted native run identity digest is required')
    expected = {'images': False, 'action_mode': 'text', 'timing': 'action-stepped', 'native_truncation': False}
    if value['capabilities'] != expected or type(value['max_steps']) is not int or value['max_steps'] != 10000:
        raise ValueError('unsupported AgenticSTS capabilities or action budget')
    if value['metric_spec'] != {'primary': 'win_score', 'reducer': 'family_macro',
                                'reducer_version': '1.0.0', 'success_label': 'native_victory'}:
        raise ValueError('unsupported AgenticSTS metric profile')
