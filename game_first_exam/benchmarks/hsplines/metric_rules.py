"""Check native live evidence. City score is the engine value, never a proxy."""
def validate_metrics(final, instance):
    m = final["metrics"]
    stats = m["native_stats"]
    census = stats["census"]
    months, zero = m["months"], m["zero_funds_months"]
    horizon = instance["horizon_months"]
    values = [months, zero, m["population"], m["city_score"], m["funds"],
              *(stats[k] for k in ("cityTime", "population", "score", "funds", "year", "month")),
              *(census[k] for k in ("resPop", "comPop", "indPop"))]
    if any(type(n) is not int or n < 0 for n in values):
        raise ValueError("invalid native city counters")
    if (months > min(horizon, final["steps"] * 24) or stats["cityTime"] != months * 4
            or (stats["year"] - 1900, stats["month"]) != divmod(months, 12)
            or zero > min(months, 35) or (zero and m["funds"])):
        raise ValueError("inconsistent city clock or insolvency")
    population = (census["resPop"] + 8 * (census["comPop"] + census["indPop"])) * 20
    if (population != m["population"] or population != final["return"] or population != stats["population"]
            or m["city_score"] != stats["score"] or stats["score"] > 1000 or m["funds"] != stats["funds"]
            or (months == 0 and (population or stats["score"] != 500))
            or (final["steps"] == 0 and stats["funds"] != 20000)):
        raise ValueError("inconsistent native city metrics")
    bankrupt = zero >= 12
    completed = months == horizon and not bankrupt
    if (m["bankrupt"] is not bankrupt or m["horizon_completed"] is not completed
            or final["success"] is not completed or final["terminated"] is not (completed or bankrupt)
            or final["truncated"]):
        raise ValueError("inconsistent city termination")
