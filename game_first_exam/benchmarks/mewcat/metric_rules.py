LEVELS = {'board01': [1], 'board06': [6], 'board02': [2], 'board03': [3], 'board05': [5], 'board08': [8], 'board09': [9], 'board07': [7], 'board04': [4]}


def validate_metrics(final, instance):
    m = final["metrics"]
    levels = LEVELS[instance["family"]]
    n = m["cleared"]
    if any(type(m[k]) is not int or m[k] < 0 for k in
           ("win", "cleared", "level", "decisions")):
        raise ValueError("Invalid counters")
    won = n == len(levels)
    if (m["family"] != instance["family"] or m["decisions"] != final["steps"]
            or n > min(len(levels), final["steps"]) or type(m["lost"]) is not bool
            or m["level"] != levels[min(n, len(levels)-1)]
            or type(m["won"]) is not bool
            or won != m["won"] or (won and m["lost"])
            or m["win"] != int(won) or final["success"] != won
            or final["return"] != int(won) or final["truncated"]
            or final["terminated"] != (won or m["lost"])):
        raise ValueError("Inconsistent level progression")
