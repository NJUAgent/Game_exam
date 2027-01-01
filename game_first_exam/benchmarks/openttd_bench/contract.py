"""Delegate to the shared client contract while retaining the actual collection policy."""

CUTOFF_NOTES = {"collection": "Harbor times your company control session, including thinking, tools and waits. Installation and automatic settlement are separate. During direct play, use time_left_s in each observation. During coding, use ottd-time in the tool shell. Both are estimates. Allow for launch overhead. The monitor starts during setup and is not the company control clock."}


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
