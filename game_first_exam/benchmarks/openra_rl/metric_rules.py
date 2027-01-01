"""Check the sealed schedule, native metrics and score independently of the controller."""
import math
import re
from statistics import mean

from config_schema import mapping

COUNTS = ("wins", "losses", "draws", "timeouts", "invalid")
OUTCOMES = ("win", "lose", "draw", "timeout", "invalid")
COMMON = {"group", "seed", "program_sha256", "replay_sha256", "ticks"}
COSTS = ("kills_cost", "deaths_cost", "assets_value", "cash")
DIGEST = re.compile("[0-9a-f]{64}")


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def check_row(row, group, seed, digest, limit):
    if (row["group"] != group or type(row["seed"]) is not int or row["seed"] != seed
            or row["program_sha256"] != digest or not DIGEST.fullmatch(row["replay_sha256"])
            or type(row["ticks"]) is not int or not 0 < row["ticks"] <= limit):
        raise ValueError("Invalid or out-of-order native match")
    if "invalid" in row:
        mapping(row, COMMON | {"invalid", "failure"})
        if row["invalid"] is not True or row["failure"] not in ("callback_timeout", "invalid_reply"):
            raise ValueError("Invalid controller failure")
        return "invalid"
    mapping(row, COMMON | set(COSTS) | {"result", "win", "kd_ratio"})
    if (digest == "missing" or row["result"] not in OUTCOMES[:-1] or type(row["win"]) is not bool
            or row["win"] != (row["result"] == "win")
            or any(type(row[k]) is not int or row[k] < 0 for k in COSTS)
            or not number(row["kd_ratio"]) or row["kd_ratio"] != row["kills_cost"] / max(row["deaths_cost"], 1)):
        raise ValueError("Inconsistent native outcome or cost")
    return row["result"]


def grade_rows(instance, rows):
    from openra_rl_util.rubrics import compute_composite_score_from_games
    cfg = instance["native"]
    count = len(cfg["seeds"])
    if len(rows) != len(cfg["groups"]) * count or len(rows) != instance["max_steps"]:
        raise ValueError("Incomplete controller exam")
    digest = rows[0]["program_sha256"]
    if digest != "missing" and not DIGEST.fullmatch(digest):
        raise ValueError("Invalid program digest")
    if len({r["replay_sha256"] for r in rows}) != len(rows):
        raise ValueError("Duplicate native replay")
    metrics = {}
    for index, group in enumerate(cfg["groups"]):
        batch = rows[index * count:(index + 1) * count]
        outcomes = [check_row(row, group, seed, digest, cfg["max_ticks"])
                    for row, seed in zip(batch, cfg["seeds"])]
        valid = [r for r in batch if "invalid" not in r]
        # The pinned native library averages games. Invalid callbacks stay in the denominator.
        score = compute_composite_score_from_games(valid) * len(valid) / count if valid else 0.0
        metrics[group + "_score"] = score
        for field, outcome in zip(COUNTS, OUTCOMES):
            metrics[group + "_" + field] = outcomes.count(outcome)
        metrics[group + "_win_rate"] = outcomes.count("win") / count
    metrics["exam_score"] = mean(metrics[g + "_score"] for g in cfg["groups"])
    for field in COUNTS:
        metrics[field] = sum(metrics[g + "_" + field] for g in cfg["groups"])
    metrics["win_rate"] = metrics["wins"] / len(rows)
    return metrics


def summary_keys(groups):
    return (set(COUNTS) | {"exam_score", "win_rate"}
            | {g + "_" + k for g in groups for k in (*COUNTS, "win_rate", "score")})


def check_summary(metrics, groups, count):
    if any(not number(metrics[k]) for k in summary_keys(groups)):
        raise ValueError("Missing or nonfinite match metrics")
    for group in groups:
        prefix = group + "_"
        counts = [metrics[prefix + k] for k in COUNTS]
        if any(not 0 <= x <= count or int(x) != x for x in counts) or sum(counts) != count:
            raise ValueError("Impossible match counts")
        wins = metrics[prefix + "wins"]
        valid = count - metrics[prefix + "invalid"]
        if (not 0 <= metrics[prefix + "score"] <= 100
                or not math.isclose(metrics[prefix + "win_rate"], wins / count)
                or not 50 * wins / count - 1e-9 <= metrics[prefix + "score"] <= 50 * (wins + valid) / count + 1e-9):
            raise ValueError("Score or win rate disagrees with outcomes")
    if (any(metrics[k] != sum(metrics[g + "_" + k] for g in groups) for k in COUNTS)
            or not math.isclose(metrics["win_rate"], metrics["wins"] / (len(groups) * count))
            or not math.isclose(metrics["exam_score"], mean(metrics[g + "_score"] for g in groups))):
        raise ValueError("Inconsistent aggregate metrics")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    cfg = instance["native"]
    mapping(metrics, summary_keys(cfg["groups"]) | {"evidence_sha256"})
    check_summary(metrics, cfg["groups"], len(cfg["seeds"]))
    if (not DIGEST.fullmatch(metrics["evidence_sha256"])
            or final["steps"] != instance["max_steps"] or final["reason"] != "native_terminated"
            or final["success"] != (metrics["wins"] == instance["max_steps"])
            or not math.isclose(final["return"], metrics["exam_score"], abs_tol=1e-10)):
        raise ValueError("Inconsistent exam result")
