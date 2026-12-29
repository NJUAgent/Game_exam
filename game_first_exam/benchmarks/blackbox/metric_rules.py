from puzzle_metrics import validate_metrics as validate_native


def validate_metrics(final, instance):
    validate_native(final, instance)
    metrics = final["metrics"]
    if (type(metrics["success"]) is not int or type(metrics["normalized_score"]) is not int
            or metrics["normalized_score"] != 100 * metrics["success"]):
        raise ValueError("invalid Black Box normalized score")
