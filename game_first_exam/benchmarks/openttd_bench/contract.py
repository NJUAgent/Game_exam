"""Delegate to the shared client contract while retaining the actual collection policy."""

CUTOFF_NOTES = {"collection": "Harbor times your company control session, including thinking, tools and waits. Installation and automatic settlement are separate. Run `ottd-time` in a Codex or Claude tool shell for an estimate since the agent process started. Allow for launch overhead. A null estimate means the clock is unavailable. The resource monitor starts during environment setup. Ignore its time_left_s and deadline_utc for this task."}


def validate_instance(value, schema):
    # The standalone verifier has the runtime and the registered sibling schema.
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    from benchmark_tools.client_exam import validate_layout as validate
    return validate(exam, schema, images=images, schema_file=schema_file)
