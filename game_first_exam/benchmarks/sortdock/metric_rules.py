"""Verify the native FIFO deliveries, rejected dock clicks and 120-second clock."""

# Random stream, native level and minimum final score.
TARGETS = {
    "inbound": (46, 1, 60),
    "parcel": (92, 2, 150),
    "queue": (138, 3, 240),
    "customs": (184, 4, 320),
    "freight": (230, 5, 400),
    "transfer": (276, 6, 480),
    "rush": (322, 7, 560),
    "terminal": (368, 8, 640),
    "warehouse": (414, 9, 720),
    "nightshift": (460, 9, 720),
    "airbridge": (506, 9, 720),
    "lastcall": (552, 9, 720),
}

STEP_MS = 64
CLOCK_SECONDS = 120
MAX_STEPS = CLOCK_SECONDS * 1000 // STEP_MS


def validate_metrics(final, instance):
    family = instance["family"]
    seed, level, minimum = TARGETS[family]
    metrics = final["metrics"]
    steps = final["steps"]
    if instance["seed"] != seed or metrics["family"] != family:
        raise ValueError("Wrong warehouse or seed")
    if any(type(metrics[k]) is not int for k in ("win", "total", "done", "seconds", "score")):
        raise ValueError("Expected integer results")
    if metrics["total"] != 4 * level or not 0 <= steps <= MAX_STEPS:
        raise ValueError("Unexpected order count or duration")

    last_step = deliveries = score = 0
    needs_pickup = True
    for step, delta in metrics["dock_events"]:
        if type(step) is not int or type(delta) is not int or delta not in (-10, 20):
            raise ValueError("Invalid dock event")
        if not last_step + 1 + int(needs_pickup) <= step <= steps:
            raise ValueError("A dock check needs a held parcel")
        if deliveries == metrics["total"]:
            raise ValueError("Delivery after the level ended")
        last_step = step
        needs_pickup = delta == 20
        deliveries += int(needs_pickup)
        score += delta
    if metrics["done"] != deliveries or metrics["score"] != score or final["return"] != score:
        raise ValueError("Native shipment count or score mismatch")

    complete = deliveries == metrics["total"]
    if complete and last_step != steps:
        raise ValueError("Actions after the last delivery")
    # The click occurs halfway through the decision. The final shipment cancels the timer.
    elapsed_ms = steps * STEP_MS - (STEP_MS // 2 if complete else 0)
    remaining = CLOCK_SECONDS - elapsed_ms // 1000
    if metrics["seconds"] != remaining or final["terminated"] != (complete or remaining == 0):
        raise ValueError("Incorrect timer or termination")
    won = complete and score >= minimum
    if final["truncated"] or metrics["win"] != int(won) or final["success"] != won:
        raise ValueError("Incorrect warehouse verdict")
