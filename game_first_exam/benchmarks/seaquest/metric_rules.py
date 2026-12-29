from ale_metrics import validate_metrics as validate_return


def validate_metrics(final, instance):
    metrics = dict(final["metrics"])
    refill = metrics.pop("refill_completed", None)
    required = instance["family"] != "patrol"
    if type(refill) is not bool or (refill and (not required or final["steps"] == 0)):
        raise ValueError("invalid Seaquest refill result")
    validate_return({**final, "metrics": metrics}, instance, eligible=not required or refill)
