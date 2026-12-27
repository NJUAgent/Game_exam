"""Delegate to the shared client contract while retaining the actual collection policy."""

CUTOFF_NOTES = {"collection": "The wall-clock budget covers development, local tests and saving /app/output/solution.py. Harbor stops your session at the deadline. The last regular file is evaluated in hidden offline matches after the session. Match limits are separate. Check /run/rcb-limits/usage.json for the remaining development time."}


def validate_instance(value, schema):
    # The standalone verifier has the runtime and the registered sibling schema.
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    from benchmark_tools.client_exam import validate_layout as validate
    if not (exam.path / "environment/sim/controller-submission").is_file():
        raise ValueError("Missing sealed controller delivery marker")
    return validate(exam, schema, images=images, schema_file=schema_file)
