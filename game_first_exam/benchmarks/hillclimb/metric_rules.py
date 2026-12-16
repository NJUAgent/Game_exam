# Checkpoints in the native high-water distance (whole metres).
GOALS = {"meadow": 25, "bank": 50, "saddle": 85, "ravine": 130, "crests": 180,
         "traverse": 245, "hills": 320, "ridge": 400, "endurance": 500}


def validate_metrics(final, instance):
    m = final["metrics"]
    target = GOALS[instance["family"]]
    for k in ("win", "metres", "ticks", "decisions", "target"):
        if type(m[k]) is not int or m[k] < 0:
            raise ValueError("Invalid race counter")
    n = final["steps"]
    won = m["metres"] >= target and not m["crashed"]
    credit = min(4 + int(won), 5 * m["metres"] // target) / 5
    if (m["decisions"] != n or m["target"] != target or m["family"] != instance["family"]
            or m["ticks"] > 6 * n or m["ticks"] < max(0, 6 * n - 5)
            or type(m["crashed"]) is not bool or m["metres"] > 1000
            or m["win"] != won or m["checkpoints"] != credit
            or final["success"] != won or final["terminated"] != (won or m["crashed"])
            or (not final["truncated"] and not final["terminated"] and m["ticks"] != 6 * n)
            or (not n and (m["metres"] or m["crashed"]))):
        raise ValueError("Inconsistent race progress")
