"""Delegate to the shared client contract while retaining the actual collection policy."""

CUTOFF_NOTES = {"collection": "When you stop or reach the wall-clock limit, the same simulation continues with wait actions through step 200. All 200 steps count toward the task score. Check /run/rcb-limits/usage.json for your remaining control time."}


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
