"""Frozen native submission task assembly; called only by trusted game registry."""

CUTOFF_NOTE = (
    "This is the wall-clock development budget, including reading, editing, compiling and local game tests. "
    "At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. "
    "Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. "
    "The game's simulation time and per-turn bot computation limits are separate from this development budget.")


def cutoff_note(bench, name, mode):
    return CUTOFF_NOTE


def validate_instance(value, schema):
    from submissions.submission_config import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from game_exams import instance_interface
    return instance_interface(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from game_registry import ROOT
    from task_conventions import rcb_monitor_inject

    task, config, _ = exam
    if exam.mode != 'standard' or config['metadata'].get('protocol') != schema.PROTOCOL:
        raise ValueError('submission games require their explicit standard submission protocol')
    # A private practice opponent closes after the submission is frozen.
    compose = (task / "environment/docker-compose.yaml").read_text()
    services = rcb_monitor_inject.service_names(compose)
    expected_hooks = ["rcb_monitor", "main"] + (["sim"] if "sim" in services else [])
    if [x["service"] for x in config["verifier"]["collect"]] != expected_hooks:
        raise ValueError('submission collection must seal monitor, stop agent and close any practice sim')
    expected = {f'/tests/{name}.py': ROOT / 'game_first_exam/runtime/submissions' / f'{name}.py'
                for name in ('submission_config', 'submission_grade', 'sandbox')}
    expected['/tests/instance_schema.py'] = schema_file
    expected['/tests/adapter.py'] = schema_file.with_name('adapter.py')
    expected['/tests/config_schema.py'] = ROOT / 'game_first_exam/runtime/config_schema.py'
    expected['/tests/reducers.py'] = ROOT / 'game_first_exam/runtime/reducers.py'
    copied, errors = files_image.copied_from(task / 'tests/Dockerfile', index=images)
    if errors or any(copied.get(target) != source for target, source in expected.items()):
        raise ValueError(f'{task.name}: missing/stale submission verifier binding: {errors}')
    # Every selected native source is frozen in both development and verifier images.
    for filename in ('environment/Dockerfile', 'tests/Dockerfile'):
        copied, errors = files_image.copied_from(task / filename, index=images)
        for target, source in schema.NATIVE_BINDINGS.items():
            actual_target = '/app/game/' + target.split('/workspace/', 1)[1] if filename.startswith('environment/') else target
            if copied.get(actual_target) != ROOT / source:
                raise ValueError(f'{filename}: missing native engine binding {target}')
        if errors:
            raise ValueError(str(errors))
    return task / 'environment/instance.json'
