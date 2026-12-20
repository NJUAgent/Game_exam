"""Check match results against the winner reported by the game."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if metrics["ticks"] != final["steps"] or metrics["opponent"] != instance["opponent"]:
        raise ValueError("Match does not agree with the sealed run")
    if metrics["winner"] not in (None, 1, 2) or final["truncated"]:
        raise ValueError("Invalid TextCraft outcome")
    finished = (
        metrics["winner"] is not None
        or metrics["ticks"] == instance["max_steps"]
        or metrics["centers"] == [0, 0]
    )
    if finished != final["terminated"]:
        raise ValueError("Unexpected match termination")
    expected = {(1, 0): 1, (0, 1): 2, (1, 1): None, (0, 0): None}
    if expected[tuple(metrics["centers"])] != metrics["winner"]:
        raise ValueError("Winner disagrees with surviving command centers")
    win = metrics["winner"] == 1
    if final["success"] != win or metrics["win"] != int(win) or final["return"] != int(win):
        raise ValueError("Invalid TextCraft score")
