from match_metrics import check


def validate_metrics(final, instance):
    check(final, instance, draws=((0, 0), (0.5, 0.5)))
    # Blue moves first: the native turn limit is reached on its last submission.
    at_limit = final["steps"] == instance["max_steps"]
    if (at_limit and not final["terminated"]) or (not at_limit and final["metrics"]["native_returns"] == [0.5, 0.5]):
        raise ValueError("inconsistent Hive turn limit")
