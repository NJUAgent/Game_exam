"""Score each accepted map separately in the main suite. Older tasks use their own rules."""

LEVELS_PER_GAME = 5


def validate_metrics(final, instance):
    metrics = final["metrics"]
    target = LEVELS_PER_GAME * len(instance["game_id"].split("-"))
    if type(metrics.get("levels_completed")) is not int:
        raise ValueError("invalid number of completed levels")
    keys = {"levels_completed", "win_levels", "won", "steps"}
    if instance["metric_spec"]["primary"] == "map_score":
        keys.update(("map_results", "map_score"))
        bits, score = metrics.get("map_results"), metrics.get("map_score")
        if (
            not isinstance(bits, list)
            or len(bits) != target
            or any(type(bit) is not int or bit not in (0, 1) for bit in bits)
            or sum(bits) != metrics["levels_completed"]
            or type(score) not in (float, int)
            or score != sum(bits) / target
        ):
            raise ValueError("inconsistent per-map results")
    if set(metrics) != keys:
        raise ValueError("wrong metric keys")
    if metrics["win_levels"] != target or not 0 <= metrics["levels_completed"] <= target:
        raise ValueError("invalid level counts")
    if metrics["won"] not in (0, 1) or metrics["won"] != int(metrics["levels_completed"] == target):
        raise ValueError("inconsistent won")
    if type(metrics["steps"]) is not int or not 0 <= metrics["steps"] <= instance["max_steps"]:
        raise ValueError("invalid steps")
    if final["success"] != (bool(metrics["won"]) and not final["sim_error"]):
        raise ValueError("inconsistent success")
