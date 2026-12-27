"""Two independent drills per exam, in the order shown here."""

PAIRS = {
    "button": ("draw-01", "draw-02"),
    "guard": ("guard-01", "draw-03"),
    "corners": ("guard-02", "guard-03"),
    "traffic": ("draw-04", "draw-05"),
    "removal": ("takeout-01", "takeout-03"),
    "angles": ("takeout-04", "takeout-05"),
    "freezes": ("freeze-01", "freeze-03"),
    "peels": ("peel-01", "peel-02"),
    "rolls": ("hit-roll-01", "hit-roll-02"),
    "final": ("freeze-02", "takeout-02"),
}
# Attempts are counted at settlement, distinct from input decisions.
ATTEMPTS = {"button": 6, "guard": 4, "corners": 3, "traffic": 2,
            "removal": 1, "angles": 1, "freezes": 1, "peels": 1, "rolls": 1, "final": 1}
GOALS = {"hit-roll-01": "bronze", "peel-01": "silver"}
POINTS = {"none": 0, "bronze": 1, "silver": 2, "gold": 4}


# Inclusive limits from the 20 challenges at cc2567b. The verifier uses its
# own copy so a reported medal cannot be justified by changing a shot's cuts.
MEDALS = ("gold", "silver", "bronze")
LIMITS = {
    "draw-01": (0.12, 0.24, 0.40),
    "draw-02": (0.15, 0.30, 0.50),
    "draw-03": (0.20, 0.35, 0.55),
    "draw-04": (0.18, 0.34, 0.56),
    "draw-05": (0.14, 0.28, 0.46),
    "takeout-01": (0.16, 0.30, 0.50),
    "takeout-02": (0.18, 0.32, 0.55),
    "takeout-03": (0.18, 0.33, 0.54),
    "takeout-04": (0.22, 0.38, 0.60),
    "takeout-05": (0.20, 0.36, 0.58),
    "guard-01": (0.14, 0.28, 0.48),
    "guard-02": (0.16, 0.30, 0.52),
    "guard-03": (0.16, 0.30, 0.52),
    "freeze-01": (0.12, 0.24, 0.42),
    "freeze-02": (0.12, 0.24, 0.42),
    "freeze-03": (0.16, 0.28, 0.48),
    "hit-roll-01": (0.18, 0.32, 0.56),
    "hit-roll-02": (0.18, 0.34, 0.58),
    "peel-01": (0.16, 0.30, 0.50),
    "peel-02": (0.18, 0.32, 0.54),
}


def medal_for(event, value):
    for name, limit in zip(MEDALS, LIMITS[event]):
        if value <= limit:
            return name
    return "none"


def points(event, medal):
    return min(1.0, POINTS[medal] / POINTS[GOALS.get(event, "gold")])
