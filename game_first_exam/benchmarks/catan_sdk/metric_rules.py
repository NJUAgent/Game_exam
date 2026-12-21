"""Catan per-match scoring, outcome counts and consistency checks."""
import math
import re
from statistics import mean

from config_schema import mapping
from instance_schema import GROUPS, MATCHES, MAX_TURNS, PER_GROUP, SETUP, TARGET, WEIGHTS_PCT, schedule

COUNTS = ("wins", "losses", "turn_limits", "invalid")
STATS = (*COUNTS, "win_rate")
GROUP_FIELDS = (*STATS, "score", "mean_vp", "place")
SUMMARY = {"exam_score", *STATS} | {g + "_" + k for g in GROUPS for k in GROUP_FIELDS}
COMMON = {"group", "seed", "seat", "order", "program_sha256"}
FINISHED = {"win", "place", "vp", "setup", "limit", "turns", "turn_limit", "game_id", "replay_sha256"}
DIGEST = re.compile("[a-f0-9]{64}")


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def points(row):
    if row.get("invalid"):
        return 0
    if row["win"]:
        return 100
    return 25 * min(1, max(0, (row["vp"] - SETUP) / (TARGET - SETUP)))


def weighted_score(metrics):
    """Weight group means only. Game counts and win rates stay unweighted."""
    return sum(metrics[g + "_score"] * weight for g, weight in WEIGHTS_PCT.items()) / 100


def check_row(row, match, digest):
    if (type(row["seed"]) is not int or type(row["seat"]) is not int
            or (row["group"], row["seed"], row["seat"], row["order"]) != match
            or row["program_sha256"] != digest):
        raise ValueError("Unexpected schedule or mixed submissions")
    if "invalid" in row:
        mapping(row, COMMON | {"invalid", "failure"})
        if (row["invalid"] is not True or row["failure"] not in ("invalid_init", "invalid_reply", "callback_timeout")
                or digest == "missing" and row["failure"] != "invalid_init"):
            raise ValueError("Invalid callback status")
        return
    mapping(row, COMMON | FINISHED)
    if (digest == "missing" or not re.fullmatch("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", row["game_id"])
            or not DIGEST.fullmatch(row["replay_sha256"])
            or any(type(row[k]) is not int for k in ("vp", "setup", "limit", "place", "turns"))
            or type(row["win"]) is not bool or type(row["turn_limit"]) is not bool
            or row["limit"] != TARGET or row["setup"] != SETUP
            or not 1 <= row["place"] <= 4 or not SETUP <= row["vp"] <= 22
            or not 1 <= row["turns"] <= MAX_TURNS + 1
            or row["turn_limit"] != (row["turns"] == MAX_TURNS + 1)
            or row["win"] and (row["turn_limit"] or row["place"] != 1 or row["vp"] < TARGET)
            or not row["win"] and not row["turn_limit"] and row["place"] == 1 and row["vp"] < TARGET):
        raise ValueError("Inconsistent native result")


def grade_rows(instance, rows):
    cfg = instance["native"]
    expected = list(schedule(cfg))
    if len(rows) != MATCHES or len(rows) != len(expected) or len(rows) != instance["max_steps"]:
        raise ValueError("Incomplete controller exam")
    digest = rows[0]["program_sha256"]
    if digest != "missing" and not DIGEST.fullmatch(digest):
        raise ValueError("Invalid submission digest")
    for row, match in zip(rows, expected):
        check_row(row, match, digest)
    valid = [r for r in rows if "invalid" not in r]
    for key in ("game_id", "replay_sha256"):
        if len({r[key] for r in valid}) != len(valid):
            raise ValueError("Duplicate SDK recording")
    metrics = {}
    for g in GROUPS:
        batch = [r for r in rows if r["group"] == g]
        played = [r for r in batch if "invalid" not in r]
        wins = sum(r["win"] for r in played)
        caps = sum(r["turn_limit"] for r in played)
        values = dict(score=mean(map(points, batch)), wins=wins, win_rate=wins / len(batch),
                      losses=len(played) - wins - caps, turn_limits=caps, invalid=len(batch) - len(played),
                      mean_vp=mean(r["vp"] for r in played) if played else 0,
                      place=mean(r["place"] for r in played) if played else 0)
        metrics.update({g + "_" + k: v for k, v in values.items()})
    metrics["exam_score"] = weighted_score(metrics)
    for k in COUNTS:
        metrics[k] = sum(metrics[g + "_" + k] for g in GROUPS)
    metrics["win_rate"] = metrics["wins"] / MATCHES
    return metrics


def check_summary(metrics):
    if any(not number(metrics.get(k)) for k in SUMMARY):
        raise ValueError("Missing or nonfinite match metrics")
    for g in GROUPS:
        m = {k: metrics[g + "_" + k] for k in GROUP_FIELDS}
        count = PER_GROUP[g]
        if (any(not 0 <= m[k] <= count or int(m[k]) != m[k] for k in COUNTS)
                or sum(m[k] for k in COUNTS) != count):
            raise ValueError("Inconsistent match count")
        n = count - m["invalid"]
        wins = m["wins"]
        extra = (m["score"] * count - 100 * wins) * (TARGET - SETUP) / 25
        # Each winning player has at least ten VP. Each other match adds at most eight VP of credit.
        if (not 0 <= extra <= (n - wins) * (TARGET - SETUP) or extra != round(extra)
                or not math.isclose(m["win_rate"], wins / count)
                or not 0 <= m["mean_vp"] <= 22 or not 0 <= m["place"] <= 4):
            raise ValueError("Score and match outcomes disagree")
        # Use integer totals so 10/7 is not rejected as greater than 4 - 18/7.
        vp = round(m["mean_vp"] * n)
        place = round(m["place"] * n)
        if (not SETUP * n + (TARGET - SETUP) * wins + extra <= vp <= 22 * n
                or not n <= place <= 4 * n - 3 * wins
                or m["mean_vp"] != (vp / n if n else 0)
                or m["place"] != (place / n if n else 0)):
            raise ValueError("VP or place disagrees with completed matches")
    if (any(metrics[k] != sum(metrics[g + "_" + k] for g in GROUPS) for k in COUNTS)
            or not math.isclose(metrics["win_rate"], metrics["wins"] / MATCHES)
            or not math.isclose(metrics["exam_score"], weighted_score(metrics))):
        raise ValueError("Inconsistent aggregate metrics")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    mapping(metrics, SUMMARY | {"evidence_sha256"})
    check_summary(metrics)
    if (not DIGEST.fullmatch(metrics["evidence_sha256"])
            or final["steps"] != instance["max_steps"] or final["reason"] != "native_terminated"
            or final["success"] != (metrics["wins"] == MATCHES)
            or not math.isclose(final["return"], metrics["exam_score"], abs_tol=1e-10)):
        raise ValueError("Inconsistent exam result")
