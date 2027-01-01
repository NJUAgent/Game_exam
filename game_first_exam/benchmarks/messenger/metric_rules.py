"""Validate the original win condition against trusted simulator evidence."""
import math

from config_schema import mapping


def validate_metrics(final, instance):
    if instance["family"] == "program":
        return validate_program_metrics(final, instance)
    metrics = final["metrics"]
    mapping(metrics, {"success", "native_return", "native_steps", "native_last_reward"}, label="MESSENGER metrics")
    if type(metrics["native_steps"]) is not int or metrics["native_steps"] != final["steps"]:
        raise ValueError("MESSENGER native ticks disagree with the service")
    if type(metrics["native_return"]) not in (float, int) or metrics["native_return"] != final["return"]:
        raise ValueError("MESSENGER native return disagrees with the service")
    reward = metrics["native_last_reward"]
    if type(reward) not in (float, int) or not math.isfinite(reward) or (not final["steps"] and reward != 0):
        raise ValueError("invalid MESSENGER final native reward")
    won = final["terminated"] and reward == 1.0
    if final["success"] != won or type(metrics["success"]) is not int or metrics["success"] != int(won):
        raise ValueError("MESSENGER success requires a native terminal reward of 1")


def grade_rows(instance, rows):
    """Score only a complete frozen schedule from one submission."""
    import re
    from statistics import mean
    import program

    cfg = instance["schedule"]
    if len(rows) != instance["max_steps"]:
        raise ValueError("Expected one complete controller exam")
    digest = rows[0]["program_sha256"]
    if digest != "missing" and not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Invalid controller digest")
    schedule = program.matches({**cfg, "seed": instance["seed"]})
    for row, expected in zip(rows, schedule, strict=True):
        if type(row["seed"]) is not int or (row["group"], row["seed"]) != expected:
            raise ValueError("Unexpected group or seed in controller exam")
        if row["program_sha256"] != digest:
            raise ValueError("Mixed submissions")
        actions, rewards = row["actions"], row["rewards"]
        cap = cfg["steps"][cfg["groups"].index(row["group"])]
        if (len(actions) != len(rewards) or len(actions) > cap or (digest == "missing" and actions)
                or any(type(x) is not int or x not in range(5) for x in actions)
                or any(type(x) not in (int, float) or not math.isfinite(x) for x in rewards)
                or type(row["done"]) is not bool or not re.fullmatch("[0-9a-f]{64}", row["trace"])):
            raise ValueError("Invalid episode evidence")
    metrics = {}
    for group in cfg["groups"]:
        games = [r for r in rows if r["group"] == group]
        if len(games) != cfg["episodes"]:
            raise ValueError("Incomplete group")
        metrics.update({group + "_" + k: v for k, v in program.score(games).items()})
    metrics["exam_score"] = mean(metrics[g + "_score"] for g in cfg["groups"])
    return metrics


def validate_program_metrics(final, instance):
    from statistics import mean
    m = final["metrics"]
    groups = instance["schedule"]["groups"]
    mapping(m, {"exam_score", "evidence_sha256"} | {g + "_" + k for g in groups for k in
            ("score", "pickup", "delivery", "missing_submission", "episodes_with_actions")})
    for g in groups:
        pickup, delivery = m[g + "_pickup"], m[g + "_delivery"]
        if not (0 <= delivery <= pickup <= 1 and math.isclose(m[g + "_score"], 100 * (pickup + 2 * delivery) / 3)):
            raise ValueError("Inconsistent group score")
    actual = mean(m[g + "_score"] for g in groups)
    if (final["steps"] != instance["max_steps"] or final["reason"] != "native_terminated"
            or final["success"] != (actual == 100) or actual != m["exam_score"]
            or not math.isclose(final["return"], actual, abs_tol=1e-10)):
        raise ValueError("Inconsistent controller exam result")
