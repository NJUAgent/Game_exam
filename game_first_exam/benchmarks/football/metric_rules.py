"""Check engine scoreboard and native scoring increments."""
def validate_metrics(final, instance):
    metrics = final["metrics"]
    home = metrics.get("home_goals")
    away = metrics.get("away_goals")
    if type(home) is not int or type(away) is not int or home < 0 or away < 0 or home + away > 1:
        raise ValueError("invalid Academy scoreboard")
    if (
        metrics != {"home_goals": home, "away_goals": away, "native_return": final["return"],
                    "success": int(final["success"])}
        or final["return"] != home - away
        or final["success"] != (home > 0)
    ):
        raise ValueError("inconsistent Academy outcome")
