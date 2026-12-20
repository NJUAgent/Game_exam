"""Award one tenth of the score per 200 points, up to 2,000 points."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    score, deaths, success = (metrics[k] for k in ("score", "deaths", "success"))
    if type(score) is not int or score < 0 or metrics["seed"] != instance["seed"]:
        raise ValueError("Invalid native score or seed")
    if type(deaths) is not int or deaths not in (0, 1):
        raise ValueError("Invalid native death count")
    if type(success) is not int or success != int(score >= 2000):
        raise ValueError("Score and goal disagree")
    score_fraction = min(10, score // 200) / 10
    if type(metrics["score_fraction"]) is not float or metrics["score_fraction"] != score_fraction:
        raise ValueError("Native score and score band disagree")
    if final["terminated"] != bool(success or deaths):
        raise ValueError("Terminal flag disagrees with native result")
    if final["success"] != bool(success) or final["return"] != score:
        raise ValueError("Score increments disagree with native result")
