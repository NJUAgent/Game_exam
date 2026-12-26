"""Grade trusted counters independently of the engine and agent files."""


# FixedStepClock repeats 17, 17, 16 ms twice per decision. GameSession
# starts at the same phase after a pause. The player profile has no week holds.
_TICK_PREFIX_MS = (17, 34, 50, 67, 84, 100)


def _full_decisions_fit(steps, elapsed):
    """Can complete decisions at 0x (pause), 1x, 2x or 4x take this long?"""
    units, remainder = divmod(elapsed, _TICK_PREFIX_MS[-1])
    if units < 0 or remainder:
        return False
    # 4x replaces two 2x decisions, and 2x replaces two 1x decisions.
    # The minimum count suffices because all remaining decisions can be paused.
    fast, rest = divmod(units, 4)
    return fast + rest // 2 + rest % 2 <= steps


def _clock_reachable(steps, elapsed, terminated):
    if not terminated:
        return _full_decisions_fit(steps, elapsed)
    # Only game over can stop the last decision after 1..6 active ticks.
    # Input is dispatched once, so the speed is fixed throughout that prefix.
    return elapsed >= 40000 and any(
        _full_decisions_fit(steps - 1, elapsed - speed * prefix)
        for speed in (1, 2, 4) for prefix in _TICK_PREFIX_MS
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if set(metrics) != {"deliveries", "simulation_time_ms"} or any(
            type(v) is not int or v < 0 for v in metrics.values()):
        raise ValueError("invalid player counters")
    score, elapsed = metrics["deliveries"], metrics["simulation_time_ms"]
    steps, limit = final["steps"], instance["native_max_steps"]
    if (score != final["return"] or final["success"] != (score > 0 and not final["sim_error"])
            or (not elapsed and score)):
        raise ValueError("inconsistent delivery score")
    if steps > limit or not _clock_reachable(steps, elapsed, final["terminated"]):
        raise ValueError("impossible player clock")
    if final["truncated"] != (steps == limit and not final["terminated"]):
        raise ValueError("inconsistent horizon")
