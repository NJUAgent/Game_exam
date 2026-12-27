"""Check the number of loops used and whether the player reached the exit."""

import math

LEVELS = {
    "echo": (0,),
    "fork": (1,),
    "parity": (2,),
    "passage": (3,),
    "toggles": (4,),
    "relay": (5,),
    "rings": (6,),
    "core": (7,),
}
EXITS = (
    (448, 224),
    (480, 288),
    (448, 352),
    (480, 288),
    (448, 384),
    (192, 32),
    (576, 703),
    (496, 478),
)
TICKS = 260


def validate_metrics(final, instance):
    metrics = final["metrics"]
    levels = LEVELS[instance["family"]]
    records = metrics["levels"]
    if (
        metrics["family"] != instance["family"]
        or not isinstance(records, list)
        or not 1 <= len(records) <= len(levels)
    ):
        raise ValueError("Wrong exam or level count")
    total = 0
    won = False
    for index, row in enumerate(records):
        level = row["level"]
        rewinds, tick = row["rewinds"], row["tick"]
        if type(level) is not int or level != levels[index]:
            raise ValueError("Unexpected level")
        if not isinstance(rewinds, list) or any(
            type(n) is not int or not 0 <= n <= TICKS for n in rewinds
        ):
            raise ValueError("Invalid replay length")
        if type(tick) is not int or not 0 <= tick <= TICKS:
            raise ValueError("Invalid loop clock")
        # Short runs end with a back action. Timeout at tick 260 is automatic.
        total += sum(n + (n < TICKS) for n in rewinds) + tick
        contact = row["contact"]
        if contact is None:
            if index != len(records) - 1 or tick == TICKS:
                raise ValueError("Advanced without clearing the level")
        else:
            if (
                tick == 0
                or not isinstance(contact, list)
                or len(contact) != 2
                or any(type(n) not in (int, float) or not math.isfinite(n) for n in contact)
                or math.dist(contact, EXITS[level]) >= 25
            ):
                raise ValueError("Missing native exit contact")
            won = index == len(levels) - 1
    if total != final["steps"] or type(metrics["win"]) is not int or metrics["win"] != int(won):
        raise ValueError("Inconsistent step count or score")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["terminated"] != won
        or final["truncated"]
    ):
        raise ValueError("Inconsistent completion claim")
