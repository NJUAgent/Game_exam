"""Reusable host checks for Exams using GameClient and its optional mode helpers."""
import hashlib
import json

LIVE_PLAN = (
    "The wall-clock budget starts with your session and includes startup, planning and tool execution. "
    "At the cutoff the live episode is sealed and graded. The simulator starts advancing only after the first "
    "accepted action plan. The service budget starts at the first request, including `spec()`. "
    "The client's `time_left_s` is capped by the session deadline in `/run/rcb-limits/usage.json`. "
    "After the clock starts, waiting and model thinking do not pause the game.")
SESSION = (
    "The wall-clock budget starts with your session and includes service startup, waiting and tool execution. "
    "At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, "
    "capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`."
)
CUTOFF_NOTES = {"live_plan": LIVE_PLAN, "session": SESSION}


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from game_exams import instance_interface
    view = instance_interface(instance, mode)
    if mode == "privileged":
        # The local session submits a versioned action file, not a live HTTP request.
        view.update(protocol="game-actions/1.0", observation_profile="native-full-observation-v1",
                    action_mode="enum", action_method="save", timing="action-stepped")
    elif mode == "realtime":
        view.update(protocol="game-realtime/1.0", action_mode="enum", action_method="submit", timing="realtime")
    else:
        view["action_method"] = "step"
        if "engine_clock" in instance:
            view["timing"] = instance["engine_clock"]
    return view


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from game_registry import ROOT

    task, config, instance = exam
    mode = exam.mode
    expected_protocol = None if mode == 'privileged' else exam.interface['protocol']
    if config['metadata'].get('protocol') != expected_protocol:
        raise ValueError(f'{task.name}: task metadata differs from instance')
    for name, expected in instance.get('asset_sha256', {}).items():
        if hashlib.sha256((task / 'environment/sim' / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'{task.name}: asset mismatch: {name}')
    paths = {
        'environment/Dockerfile': {
            '/app/game_client.py': ROOT / 'game_first_exam/runtime/game_client.py',
            '/app/service_connection.py': ROOT / 'shared/connection/service_connection.py'},
        'environment/sim/Dockerfile': {f'/srv/{name}.py': ROOT / f'game_first_exam/runtime/{name}.py'
            for name in ('server', 'contracts', 'config_schema', 'reducers', 'encoding', 'recording')},
        'tests/Dockerfile': {f'/tests/{name}.py': ROOT / f'game_first_exam/runtime/{name}.py'
            for name in ('grade', 'config_schema', 'reducers')},
    }
    paths['environment/sim/Dockerfile']['/srv/adapter.py'] = schema_file.with_name('adapter.py')
    paths['tests/Dockerfile']['/tests/metric_rules.py'] = schema_file.with_name('metric_rules.py')
    from benchmark_tools.collection import SEAL_COMMAND
    verifier = (task / 'tests/test.sh').read_text()
    sealed = any(h.get('service') == 'sim' and h.get('command', '').endswith(SEAL_COMMAND)
                 for h in config['verifier']['collect'])
    if sealed or 'episode_evidence.py' in verifier:
        collected = {a['source'].rstrip('/') for a in config['artifacts']
                     if isinstance(a, dict) and a.get('service') == 'sim'}
        required = {'/data/episode.seal.json', '/data/episode.jsonl', '/data/final.json'}
        if not sealed or 'python3 /tests/episode_evidence.py verify || exit $?' not in verifier.splitlines():
            raise ValueError(f'{task.name}: episode collection and verification must be paired')
        if '/data' not in collected and not required <= collected:
            raise ValueError(f'{task.name}: missing episode evidence artifact')
        source = ROOT / 'game_first_exam/runtime/episode_evidence.py'
        paths['environment/sim/Dockerfile']['/srv/episode_evidence.py'] = source
        paths['tests/Dockerfile']['/tests/episode_evidence.py'] = source
    for file, prefix in [('environment/sim/Dockerfile', '/srv'), ('tests/Dockerfile', '/tests')]:
        paths[file][prefix + '/instance_schema.py'] = schema_file
    if mode != 'standard':
        from modes.mode_config import validate_mode
        mode_config = validate_mode(json.loads((task / 'tests/mode.json').read_text()))
        if mode_config['mode'] != mode:
            raise ValueError('task mode and execution settings differ')
        location = 'environment/mode.json' if mode == 'privileged' else 'environment/sim/mode.json'
        if json.loads((task / location).read_text()) != mode_config:
            raise ValueError('execution settings differ between runtime and verifier')
        modes_root = ROOT / 'game_first_exam/runtime/modes'
        paths['tests/Dockerfile']['/tests/mode_grade.py'] = modes_root / 'mode_grade.py'
        paths['tests/Dockerfile']['/tests/mode_config.py'] = modes_root / 'mode_config.py'
        if mode == 'privileged':
            if mode_config['max_actions'] != instance['native_max_steps']:
                raise ValueError('replay limit must equal the native limit')
            paths.pop('environment/sim/Dockerfile')
            paths['environment/Dockerfile'] = {
                '/app/privileged.py': modes_root / 'privileged.py',
                '/app/mode_config.py': modes_root / 'mode_config.py',
                '/srv/adapter.py': schema_file.with_name('adapter.py'),
                '/srv/instance_schema.py': schema_file,
            }
            paths['tests/Dockerfile']['/srv/adapter.py'] = schema_file.with_name('adapter.py')
        else:
            paths['environment/Dockerfile']['/app/realtime_client.py'] = modes_root / 'realtime_client.py'
            paths['environment/sim/Dockerfile']['/srv/realtime_server.py'] = modes_root / 'realtime_server.py'
            paths['environment/sim/Dockerfile']['/srv/mode_config.py'] = modes_root / 'mode_config.py'
    for file, expected in paths.items():
        copied, errors = files_image.copied_from(task / file, index=images)
        if errors or any(copied.get(target) != source for target, source in expected.items()):
            raise ValueError(f'{task.name}: missing/stale public service binding in {file}: {errors}')
    collectors = config['verifier']['collect']
    services = [item['service'] for item in collectors]
    expected_services = {'privileged': ['rcb_monitor', 'main'], 'realtime': ['sim', 'rcb_monitor', 'main'], 'standard': ['rcb_monitor', 'main', 'sim']}[mode]
    extra = getattr(schema, 'EXTRA_AGENT_SERVICES', ())
    if not isinstance(extra, tuple) or any(not isinstance(name, str) or name in {'main','sim','rcb_monitor'} for name in extra) or len(set(extra)) != len(extra):
        raise ValueError('invalid trusted extra agent services declaration')
    if extra:
        if mode != 'standard':
            raise ValueError('extra agent services currently require standard collection')
        expected_services = ['rcb_monitor', 'main', *extra, 'sim']
    if services != expected_services:
        raise ValueError(f'{task.name}: invalid collection order for {mode}')
    if 'sim' in services:
        from benchmark_tools.collection import validate_sim_hook
        validate_sim_hook(task, collectors[services.index('sim')])
    return task / 'environment/sim/instance.json'
