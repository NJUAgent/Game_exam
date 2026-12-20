"""Check the required floor, remaining health, gold and deck size."""

# Random stream, hero, floor, minimum life, minimum gold, minimum deck size.
TARGETS = {
    "spark": (48, "wm", 1, 68, 0, 9),
    "twin": (49, "wh", 2, 52, 0, 9),
    "steps": (71, "pt", 3, 70, 198, 9),
    "gallery": (42, "pm", 4, 47, 232, 9),
    "inn": (62, "wt", 5, 80, 253, 9),
    "bridge": (52, "pw", 6, 42, 260, 11),
    "crossing": (72, "wm", 7, 23, 317, 14),
    "ruins": (96, "wm", 8, 46, 372, 15),
    "spring": (66, "pm", 9, 69, 374, 14),
    "vault": (56, "wm", 10, 30, 431, 16),
    "tower": (74, "pm", 11, 34, 470, 18),
    "summit": (45, "hm", 12, 61, 522, 17),
    "sanctuary": (50, "pm", 13, 60, 578, 13),
    "crown": (58, "pm", 14, 68, 702, 16),
}


def terminal(state, family):
    return state["view"] == "screen-end" or (
        state["view"] == "sm" and state["floor"] == TARGETS[family][2]
    )


def qualifies(state, family):
    _, _, floor, hp, gold, cards = TARGETS[family]
    return (
        state["floor"] == floor
        and state["hp"] >= hp
        and state["gold"] >= gold
        and len(state["deck"]) >= cards
        and state["view"] == ("screen-end" if floor == 14 else "sm")
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    won = qualifies(metrics, family)
    if metrics["family"] != family or type(metrics["win"]) is not int or metrics["win"] != int(won):
        raise ValueError("Invalid dungeon result: dungeon or win flag")
    if (
        any(type(metrics[k]) is not int or metrics[k] < 0 for k in ("floor", "hp", "gold"))
        or metrics["floor"] > min(TARGETS[family][2], final["steps"])
        or metrics["hp"] > 100
        or metrics["view"] not in ("sm", "sg", "screen-seller", "screen-card-add", "screen-end")
    ):
        raise ValueError("Invalid dungeon result: floor or player status")
    if (
        type(metrics["deck"]) is not list
        or not 9 <= len(metrics["deck"]) <= 9 + final["steps"]
        or not all(type(k) is str and k.isalnum() for k in metrics["deck"])
    ):
        raise ValueError("Invalid dungeon result: deck")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != terminal(metrics, family)
    ):
        raise ValueError("Invalid dungeon result")
