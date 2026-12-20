"""Check each blind's target before computing the score for the run."""

import math

from instance_schema import RUNS, progress_score


def validate_metrics(final, instance):
    metrics = final["metrics"]
    seed, deck, stake = RUNS[instance["family"]]
    if (instance["seed"], metrics["deck"], metrics["stake"]) != (seed, deck, stake):
        raise ValueError("Wrong run")
    count = metrics["blinds_cleared"]
    if (
        type(count) is not int
        or not 0 <= count <= 24
        or count != len(metrics["scores"])
        or count != len(metrics["targets"])
        or not count <= metrics["plays"] <= final["steps"]
        or any(
            not (math.isfinite(s) and s >= t > 0)
            for s, t in zip(metrics["scores"], metrics["targets"])
        )
    ):
        raise ValueError("Invalid blind record")
    expected = progress_score(count)
    won = count == 24
    # The native flag is set during Ante 8 boss resolution even on a failed hand.
    # Only a completed round with all 24 targets can count as a full clear.
    boss_loss = count == 23 and metrics["phase"] == "GAME_OVER" and metrics["ante"] == 8
    if (
        type(metrics["native_win"]) is not bool
        or (metrics["native_win"] != won and not boss_loss)
        or (won and metrics["phase"] != "ROUND_EVAL")
    ):
        raise ValueError("Outcome disagrees with native progress: boss blind result")
    if (
        final["terminated"] != (won or metrics["phase"] == "GAME_OVER")
        or final["truncated"]
        or final["success"] != won
        or metrics["win"] != int(won)
    ):
        raise ValueError("Outcome disagrees with native progress: round status")
    if (
        type(metrics["progress"]) not in (int, float)
        or not math.isclose(metrics["progress"], expected, rel_tol=1e-12)
        or not math.isclose(final["return"], expected, rel_tol=1e-12)
    ):
        raise ValueError("Outcome disagrees with native progress")
