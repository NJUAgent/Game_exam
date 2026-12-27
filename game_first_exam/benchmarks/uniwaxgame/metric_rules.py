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
    gem_race = level in (9, 11)
    goals = {"RAINBOW GEM!"} if gem_race else {"SEAL OPENED!"}
    defeats = {"THE SHADOW GOT THE GEM!"} if gem_race else {"THE SHADOW OPENED THE SEAL!"}
    if level in (6, 11):
        goals.add("THE SHADOW IS TRAPPED!")
        defeats.add("TRAPPED BY THE SHADOW!")
    won = metrics["result"] in goals
    loss = metrics["result"] in defeats
    if (
        metrics["family"] != instance["family"]
        or metrics["level"] != level
        or type(metrics["decisions"]) is not int
        or metrics["decisions"] != final["steps"]
    ):
        raise ValueError("Inconsistent island outcome: level or decision count")
    if (
        type(metrics["win"]) is not int
        or metrics["win"] != int(won)
        or metrics["lost"] is not loss
        or (metrics["result"] != "" and not (won or loss))
        or type(metrics["hasKey"]) is not bool
        or type(metrics["enemyKey"]) is not bool
        or (gem_race and (metrics["hasKey"] or metrics["enemyKey"]))
        or (metrics["result"] == "THE SHADOW OPENED THE SEAL!" and not metrics["enemyKey"])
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
