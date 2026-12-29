"""Check native standings and the 0–100 score against sealed TAG evidence."""
from math import isfinite

RETURNS = {"WIN_GAME": 1, "DRAW_GAME": 0, "LOSE_GAME": -1}


def _standings(metrics, instance):
    scores = metrics["native_scores"]
    tracks, tiebreak = metrics["native_tracks"], metrics["native_tiebreak"]
    if instance["benchmark"] == "lawn-and-order":
        # LawnAndOrderForwardModel.endGame: only qualifiers compete unless the round limit intervenes.
        if (tiebreak is not None or type(tracks) is not list or len(tracks) != len(scores)
                or any(type(row) is not list or len(row) != 3 or any(type(n) is not int or n < 0 for n in row)
                       for row in tracks) or list(map(sum, tracks)) != scores):
            raise ValueError("invalid TAG track evidence")
        ranks = [(min(row) >= 10, score) for row, score in zip(tracks, scores)]
        if metrics["native_round"] > 30 or (not any(q for q, _ in ranks) and metrics["native_round"] != 30):
            raise ValueError("invalid TAG qualification round")
    else:
        # Both games use one tie breaker: puddings or minus the number of bullets received.
        sushi = instance["benchmark"] == "sushi-go"
        if (tracks is not None or metrics["native_round"] != (3 if sushi else 5)
                or type(tiebreak) is not list or len(tiebreak) != len(scores)
                or any(type(n) not in (int, float) or not isfinite(n) or int(n) != n
                       or (n < 0 if sushi else n > 0) for n in tiebreak)):
            raise ValueError("invalid TAG tiebreak evidence")
        ranks = list(zip(scores, tiebreak))
    best = max(ranks)
    result = "WIN_GAME" if ranks.count(best) == 1 else "DRAW_GAME"
    return [result if rank == best else "LOSE_GAME" for rank in ranks]


def validate_metrics(final, instance):
    metrics = final["metrics"]
    for name in ("native_tick", "native_round"):
        if type(metrics[name]) is not int or metrics[name] < 0:
            raise ValueError(f"invalid TAG {name}")
    results, scores = metrics["native_results"], metrics["native_scores"]
    if final["terminated"]:
        if (metrics["native_game_status"] != "GAME_END" or type(results) is not list
                or len(results) != instance["players"] or any(result not in RETURNS for result in results)
                or type(scores) is not list or len(scores) != instance["players"]
                or any(type(score) not in (int, float) or not isfinite(score) for score in scores)
                or results != _standings(metrics, instance)):
            raise ValueError("invalid TAG terminal results")
        reward = RETURNS[results[instance["seat"]]]
    else:
        if (metrics["native_game_status"] != "GAME_ONGOING" or results is not None or scores is not None
                or metrics["native_tracks"] is not None or metrics["native_tiebreak"] is not None):
            raise ValueError("a TAG episode stopped before the native verdict")
        reward = 0
    if (final["return"] != reward or type(metrics["win"]) is not int
            or metrics["win"] != int(reward == 1) or final["success"] != (reward == 1)
            or type(metrics["normalized_score"]) is not int or metrics["normalized_score"] != 100 * metrics["win"]):
        raise ValueError("inconsistent TAG win")
