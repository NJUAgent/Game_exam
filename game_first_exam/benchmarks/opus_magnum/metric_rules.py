"""Only a parsed native victory earns credit."""
from config_schema import mapping


def validate_metrics(final, instance):
    m = final["metrics"]
    costs = {"cost", "cycles", "area", "instructions"}
    mapping(m, costs | {"solved", "completion_score"})
    won = final["success"]
    if (type(m["solved"]) is not int or m["solved"] != int(won)
            or type(m["completion_score"]) is not int or m["completion_score"] != 100 * int(won)
            or final["return"] != int(won) or final["terminated"] != won):
        raise ValueError("inconsistent solution verdict")
    for key in costs:
        if (won and (type(m[key]) is not int or m[key] < 0)) or (not won and m[key] is not None):
            raise ValueError("unexpected omsim metric")
