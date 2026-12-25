import math

TICKS_PER_SECOND = 60
HALF_SECONDS = 300


def validate_timing(leg):
    ticks, seconds, elapsed = leg.get("ticks"), leg.get("sim_seconds"), leg.get("elapsed_s")
    # The native engine adds 1/60 per tick, including stoppages. Allow floating-point
    # accumulation error, never a missing tick. The wall clock can run slower.
    if (type(ticks) is not int or ticks <= 0
            or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in (seconds, elapsed))
            or not math.isclose(seconds, ticks / TICKS_PER_SECOND, rel_tol=0, abs_tol=1e-6)):
        raise ValueError("simulation time does not match native ticks")
    if leg["reason"] == "fulltime":
        if ticks < 2 * HALF_SECONDS * TICKS_PER_SECOND or elapsed < 2 * HALF_SECONDS or leg["policy_failures"]:
            raise ValueError("full-time match violates native timing or failure rules")
    elif leg["reason"] != "policy_failure" or not leg["policy_failures"]:
        raise ValueError("match did not complete and has no attributable policy failure")


def validate_leg(leg, seed, side, hashes, *, repeat=None, live=False):
    validate_timing(leg)
    home = int(side == "away")
    numbers = [*leg["xg"], leg["xgd"]]
    if (leg["schema"] != "soccer-arena-leg/1.0" or leg["mode"] != ("live" if live else "official")
            or leg["seed"] != seed or leg["side"] != side or leg.get("repeat") != repeat
            or leg["half_length_s"] != HALF_SECONDS
            or leg["source_sha256"] != hashes or (not live and leg["versions"] != [1, 1])
            or len(leg["score"]) != 2 or len(leg["shots"]) != 2 or len(leg["xg"]) != 2
            or any(type(n) is not int or n < 0 for n in [*leg["score"], *leg["shots"]])
            or any(not math.isfinite(n) for n in numbers) or min(leg["xg"]) < 0
            or leg["xgd"] != leg["xg"][home] - leg["xg"][1 - home]):
        raise ValueError("invalid match evidence or inconsistent source/side binding")
    if live:
        seat = int(side == "away")
        histories = leg["version_history"]
        if (len(histories) != 2 or len(histories[seat]) != leg["versions"][seat]
                or len(histories[1 - seat]) != 1 or leg["versions"][1 - seat] != 1
                or [history[0]["source_sha256"] for history in histories] != hashes):
            raise ValueError("live strategy or opponent changed outside its permitted seat")
