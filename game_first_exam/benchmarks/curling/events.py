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
GOALS = {"hit-roll-01": "bronze", "peel-01": "silver"}
POINTS = {"none": 0, "bronze": 1, "silver": 2, "gold": 4}


def points(event, medal):
    return min(1.0, POINTS[medal] / POINTS[GOALS.get(event, "gold")])
