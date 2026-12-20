"""Check whether this level requires opening the seal or collecting the rainbow gem."""

LEVELS = {
    "islet": 6,
    "delta": 9,
    "seal": 4,
    "arch": 11,
    "reef": 12,
    "mist": 5,
    "channel": 8,
    "strait": 10,
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    level = LEVELS[instance["family"]]
    goals = {"RAINBOW GEM!"} if level in (9, 11) else {"SEAL OPENED!"}
    if level in (6, 11):
        goals.add("THE SHADOW IS TRAPPED!")
    won = metrics["result"] in goals
    loss = metrics["result"] in {
        "THE SHADOW GOT THE GEM!",
        "THE SHADOW OPENED THE SEAL!",
        "TRAPPED BY THE SHADOW!",
    }
    if (
        metrics["family"] != instance["family"]
        or metrics["level"] != level
        or type(metrics["turns"]) is not int
        or metrics["turns"] != final["steps"]
    ):
        raise ValueError("Inconsistent island outcome: level or turn count")
    if (
        type(metrics["win"]) is not int
        or metrics["win"] != int(won)
        or metrics["lost"] is not loss
        or bool(metrics["result"]) != (won or loss)
        or (metrics["result"] == "SEAL OPENED!" and not metrics["hasKey"])
        or (metrics["hasKey"] and metrics["enemyKey"])
    ):
        raise ValueError("Inconsistent island outcome: island objective")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or loss)
    ):
        raise ValueError("Inconsistent island outcome")
