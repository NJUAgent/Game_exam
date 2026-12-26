"""Strict frozen configuration for games evaluated from submitted source/designs."""
import re
import math
from pathlib import PurePosixPath
from config_schema import instance_schema, mapping, text, validate_metric_spec

PROTOCOL = 'game-submission/1.0'
COMMON = {'schema_version', 'protocol', 'benchmark', 'env_id', 'family', 'seed',
          'metric_spec', 'engine_commit', 'submission_files', 'observation_profile'}


def failure_score(instance):
    """Trusted native score floor; never accept a score policy from a submission."""
    score = getattr(instance_schema(instance['benchmark']), 'INVALID_SUBMISSION_SCORE', 0)
    if type(score) not in (int, float) or not math.isfinite(score):
        raise ValueError('invalid trusted submission failure score')
    return score


def validate_instance(value):
    if not isinstance(value, dict) or not isinstance(value.get('benchmark'), str):
        raise ValueError('instance benchmark required')
    schema = instance_schema(value['benchmark'])
    if getattr(schema, 'PROTOCOL', None) != PROTOCOL:
        raise ValueError('not a trusted file-submission benchmark')
    failure_score(value)
    mapping(value, COMMON | schema.FIELDS, label='submission instance')
    if value['schema_version'] != 'game-submission-instance/1.0' or value['protocol'] != PROTOCOL:
        raise ValueError('unsupported submission protocol')
    for key in ('env_id', 'family'):
        text(value[key], key)
    if type(value['seed']) is not int or not 0 <= value['seed'] < 2**31:
        raise ValueError('invalid instance seed')
    if not isinstance(value['engine_commit'], str) or not re.fullmatch('[0-9a-f]{40}', value['engine_commit']):
        raise ValueError('engine must be pinned to a commit')
    files = value['submission_files']
    if not isinstance(files, list) or not files or len(set(files)) != len(files):
        raise ValueError('invalid submission file list')
    for name in files:
        if not isinstance(name, str) or PurePosixPath(name).name != name or name in {'.', '..'}:
            raise ValueError('submission must use simple fixed filenames')
    if value['observation_profile'] not in schema.PROFILES:
        raise ValueError('unknown native submission observation profile')
    validate_metric_spec(value['metric_spec'])
    if value['metric_spec']['primary'] not in schema.METRICS or (value['metric_spec']['reducer'],value['metric_spec']['reducer_version']) not in schema.REDUCERS:
        raise ValueError('unsupported submission metric')
    schema.validate(value)
    return value
