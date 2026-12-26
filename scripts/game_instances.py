"""Validate an instance with the registered Benchmark, including standalone report replay."""
from game_schemas import load_contract, load_schema


def validate_instance(value):
    if not isinstance(value, dict) or not isinstance(value.get("benchmark"), str):
        raise ValueError("instance benchmark required")
    name = value["benchmark"]
    schema = load_schema(name)
    # All results pass through the same report reducers, even for custom engines.
    from config_schema import validate_metric_spec
    validate_metric_spec(value.get("metric_spec"))
    return load_contract(name).validate_instance(value, schema)
