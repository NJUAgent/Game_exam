"""Strict native-realtime task profiles, also used by the isolated verifier."""
import hashlib
import json

BENCHMARK = 'lolplay'
SCHEMA_VERSION = '1.0.0'
PROTOCOL = 'game-realtime/external-1.0'
COMMIT = '0b5a8f5916938b93a88d5320712cf3f09903ea8a'
HOST_HASHES = {"SOURCE.json": "42a515f7c99991760dcee25b50510ea06a893ecd1c30ea80f351ac35a858e58a", "adapter.py": "fd3ee26c90afed0d772b1c6f2344e63f9c38aa47ec191d40b3e254e1aa6654f5", "host.py": "a083ef3c3dc357be74c6362ed8df177ab628b38e95b4a786c32277b873132227", "metric_rules.py": "cd779f88ef4bac2e3c6bb38c5e26275529374e26ac4354c7f53aeeca54c8ce02", "windows_backend.py": "22b0902adb51b58ef44a9b6b7893dca7e36c1b0909300c97011dc2a36a674bbd"}
FIELDS = {'task_id', 'upstream_commit', 'duration_s', 'capture_at_deadline', 'host_sha256'}
PROFILES = {'fullscreen-png-v1'}
METRICS = {'native_score'}
REDUCERS = {('family_macro', '1.0.0')}
PROFILES_BY_ID = {1: ('caitlyn', False), 4: ('sion', True)}


def profile(task_id):
    if type(task_id) is not int or task_id not in PROFILES_BY_ID:
        raise ValueError('unsupported LOLPlay task')
    family, deadline = PROFILES_BY_ID[task_id]
    return dict(schema_version='external-instance/1.0', benchmark=BENCHMARK,
                protocol=PROTOCOL, adapter_version='1.0.0', task_id=task_id,
                env_id=f'task_{task_id:03}', family=family, seed=0,
                observation_profile='fullscreen-png-v1', upstream_commit=COMMIT,
                duration_s=600, capture_at_deadline=deadline, max_steps=100,
                host_sha256=digest(HOST_HASHES),
                capabilities=dict(images=True, timing='external-realtime', action_mode='computer_13'),
                metric_spec=dict(primary='native_score', success_label='native_success',
                                 reducer='family_macro', reducer_version='1.0.0'))


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()


def validate(value):
    if not isinstance(value, dict) or canonical(value) != canonical(profile(value.get('task_id'))):
        raise ValueError('invalid native LOLPlay profile')
    return value
