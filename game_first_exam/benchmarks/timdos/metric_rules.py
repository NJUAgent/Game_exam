"""Score completed checkpoints and require all of them for a win."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if set(metrics) != {"progress", "checkpoints", "total_checkpoints", "won", "steps"}:
        raise ValueError("wrong metric keys")
    if metrics["total_checkpoints"] != instance["checkpoints"]:
        raise ValueError("checkpoint count mismatch")
    if not 0 <= metrics["checkpoints"] <= metrics["total_checkpoints"]:
        raise ValueError("invalid checkpoint count")
    expected = metrics["checkpoints"] / metrics["total_checkpoints"]
    if abs(metrics["progress"] - expected) > 1e-9:
        raise ValueError("inconsistent progress")
    if metrics["won"] not in (0, 1) or metrics["won"] != int(
        metrics["checkpoints"] == metrics["total_checkpoints"]
    ):
        raise ValueError("inconsistent won")
    if type(metrics["steps"]) is not int or metrics["steps"] < 0:
        raise ValueError("invalid steps")
    if final["success"] != (bool(metrics["won"]) and not final["sim_error"]):
        raise ValueError("inconsistent success")
