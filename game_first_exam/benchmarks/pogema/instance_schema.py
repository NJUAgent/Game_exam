"""Frozen one-shot, locally observable POGEMA tasks."""
SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'pogema'
FIELDS = {'size', 'num_agents', 'engine_commit', 'native_max_steps'}
METRICS = {'ISR'}
PROFILES = {'isolated-local-default-v1'}
REDUCERS = {('family_macro', '1.0.0')}


def validate(value):
    sizes = {'small': (8, 4), 'practice16': (16, 16), 'practice32': (16, 32)}
    if (value['env_id'] != 'Pogema-v0' or value['engine_commit'] != '91bbceea20ab5e7fbb44727abb00209bbc759147'
            or value['native_max_steps'] != 64 or value['max_steps'] is not None
            or any(type(value[k]) is not int for k in ('size', 'num_agents', 'native_max_steps'))
            or sizes.get(value['family']) != (value['size'], value['num_agents'])):
        raise ValueError('unsupported POGEMA configuration')
    exam = value['family'] in ('practice16', 'practice32')
    if value['metric_spec']['success_label'] != 'all_arrived' or (exam and value['seed'] != 0):
        raise ValueError('invalid POGEMA scoring profile')
    if value['capabilities'] != dict(images=False, timing='action-stepped', native_truncation=True, action_mode='enum'):
        raise ValueError('unexpected capabilities')
