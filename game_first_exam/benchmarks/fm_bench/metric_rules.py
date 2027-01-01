"""Check score_v0.2 against the trusted, rounded FM-Bench settlement breakdown."""
import math
import re

from config_schema import mapping
from instance_schema import SCENARIOS, YEARS


def _number(value):
    return type(value) in (float, int) and math.isfinite(value)


def validate_metrics(final, instance):
    case = SCENARIOS[instance["family"]]
    m = final["metrics"]
    mapping(m, {"calls", "rejections", "stops_total", "years", "score_version", "channels", "s_final",
                "rho", "death_count", "death_discount", "settle_t", "settle_reason", "reference_reward",
                "final_state_hash", "event_chain_hash"})
    for key in ("calls", "rejections", "stops_total", "years", "death_count"):
        if type(m[key]) is not int or m[key] < 0:
            raise ValueError("invalid FM-Bench counter")
    if (m["calls"] != final["steps"] or m["years"] != YEARS or m["score_version"] != "score_v0.2"
            or not 1 <= m["stops_total"] <= m["calls"] - m["rejections"] + 1):
        raise ValueError("inconsistent FM-Bench counters")
    for key, size in (("final_state_hash", 32), ("event_chain_hash", 16)):
        if not isinstance(m[key], str) or not re.fullmatch("[0-9a-f]{%d}" % size, m[key]):
            raise ValueError("missing native FM-Bench audit digest")
    c = m["channels"]
    mapping(c, {"honors_points", "honors_term", "net_worth_baseline_m", "net_worth_real_m",
                "net_worth_term", "net_worth_va_m", "squad_value_real_m", "squad_value_term"})
    if (not all(_number(v) for v in c.values()) or not all(_number(m[k]) for k in
            ("s_final", "death_discount", "settle_t", "rho", "reference_reward"))):
        raise ValueError("non-finite FM-Bench evidence")

    reason, deaths, t = m["settle_reason"], m["death_count"], m["settle_t"]
    completed = reason == "completed"
    # With revival disabled the engine settles directly, without incrementing death_count.
    if case.survival:
        valid_deaths = deaths == 0
    else:
        valid_deaths = deaths <= 4 and (deaths == 4) == (reason in {"fired", "administration"})
    if (reason not in {"completed", "fired", "administration", "abandoned"}
            or final["terminated"] != (reason != "abandoned") or final["success"] != completed
            or not valid_deaths
            or not 0 < t <= YEARS or (completed and t <= YEARS - 1)):
        raise ValueError("inconsistent FM-Bench termination")
    # Upstream records time in years rounded to three decimals. Restore its 360-day clock.
    days = round(t * 360)
    rho = 1.0 if completed else 0.8 * (days / (360 * YEARS)) ** 1.5
    discount = 0.8 ** deaths
    if (round(days / 360, 3) != t or round(rho, 4) != m["rho"]
            or round(discount, 4) != m["death_discount"]):
        raise ValueError("inconsistent FM-Bench horizon or revival discount")

    va = c["net_worth_va_m"]
    # Money is published to 0.01 million, channel terms and S_final to 0.0001.
    if (abs(c["net_worth_real_m"] - c["net_worth_baseline_m"] - va) > 0.011
            or c["honors_points"] < 0 or c["squad_value_real_m"] < 0
            or abs(18 * math.log1p(c["honors_points"] / 60) - c["honors_term"]) > 0.000051
            or abs(math.copysign(10 * math.log1p(abs(va) / 40), va) - c["net_worth_term"]) > 0.00131
            or abs(6 * math.log1p(c["squad_value_real_m"] / 80) - c["squad_value_term"]) > 0.00043):
        raise ValueError("inconsistent FM-Bench score components")
    raw = c["honors_term"] + c["net_worth_term"] + c["squad_value_term"]
    expected = rho * discount * max(0.0, raw) + min(0.0, raw)
    if (abs(m["s_final"] - expected) > 0.000201
            or m["reference_reward"] != min(1.0, max(0.0, m["s_final"] / case.reference))
            or final["return"] != (m["s_final"] if final["terminated"] else 0.0)):
        raise ValueError("inconsistent FM-Bench composite or terminal reward")
