"""Check the live native status and the RLP reward it implies."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    status = metrics["native_status"]
    if type(status) is not int or status not in (-1, 0, 1):
        raise ValueError("invalid native puzzle status")
    if status < 0 and instance["benchmark"] != "blackbox":
        raise ValueError("negative native status is only defined by Black Box")
    if (metrics["success"] != int(status == 1) or final["success"] != (status == 1)
            or final["terminated"] != (status != 0) or final["truncated"]):
        raise ValueError("inconsistent puzzle outcome")
    if metrics["native_return"] != 100 * status or final["return"] != 100 * status:
        raise ValueError("inconsistent puzzle reward")
