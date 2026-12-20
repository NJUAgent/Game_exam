"""Check parcel deliveries, dock access and shift deadlines against the dispatch schedule."""

from typing import NamedTuple


# Random stream, native level and required score.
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


class Shift(NamedTuple):
    switch_limit: int
    gaps: tuple
    closures: tuple
    racks: str
    docks: str
    windows: tuple
    run_limit: int = 0
    cleanup: tuple = ()


# The two strings pin each native manifest by rack number and dock initial.
# Windows and closures are inclusive, indexed by the 1-based action clock.
SHIFTS = {
    "queue": Shift(
        8,
        (0, 0, 0),
        (),
        "123533052415",
        "ifififfgfgfg",
        (
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
            (1, 36),
        ),
    ),
    "customs": Shift(
        9,
        (0, 0, 0),
        (),
        "3135045440514045",
        "iifgffgggiiiggig",
        (
            (1, 10),
            (1, 11),
            (1, 18),
            (1, 22),
            (1, 19),
            (1, 26),
            (1, 26),
            (1, 36),
            (1, 30),
            (1, 33),
            (1, 43),
            (1, 43),
            (1, 40),
            (2, 45),
            (6, 45),
            (3, 45),
        ),
    ),
    "freight": Shift(
        12,
        (4, 4, 4),
        (),
        "23245444041523051122",
        "fggigfigigiififigfff",
        (
            (1, 15),
            (1, 13),
            (1, 19),
            (1, 19),
            (1, 20),
            (1, 30),
            (1, 25),
            (5, 34),
            (6, 35),
            (6, 35),
            (10, 39),
            (10, 39),
            (15, 44),
            (19, 48),
            (19, 48),
            (22, 51),
            (31, 57),
            (29, 57),
            (36, 57),
            (31, 57),
        ),
    ),
    "transfer": Shift(
        15,
        (5, 5, 5),
        (),
        "133205522415250340504045",
        "fgfggfgiififggfgfifffifi",
        (
            (1, 10),
            (1, 12),
            (1, 14),
            (1, 19),
            (1, 23),
            (4, 28),
            (7, 31),
            (3, 27),
            (6, 30),
            (14, 38),
            (15, 39),
            (18, 42),
            (20, 44),
            (26, 50),
            (29, 53),
            (29, 53),
            (37, 61),
            (34, 58),
            (41, 65),
            (38, 62),
            (40, 64),
            (51, 70),
            (53, 70),
            (48, 70),
        ),
        run_limit=2,
    ),
    "rush": Shift(
        18,
        (5, 5, 5),
        (),
        "4142225342015005315051453140",
        "figfgfggggfiiifgigfififiigii",
        (
            (1, 11),
            (1, 15),
            (1, 18),
            (1, 18),
            (3, 26),
            (1, 24),
            (9, 32),
            (8, 31),
            (9, 32),
            (16, 39),
            (16, 39),
            (21, 44),
            (23, 46),
            (23, 46),
            (25, 48),
            (30, 53),
            (35, 58),
            (35, 58),
            (37, 60),
            (43, 66),
            (43, 66),
            (49, 72),
            (53, 76),
            (53, 76),
            (54, 77),
            (59, 78),
            (64, 78),
            (61, 78),
        ),
        run_limit=2,
    ),
    "terminal": Shift(
        21,
        (6, 5, 5),
        (),
        "20453532135112401425001354323251",
        "ggiiigfiigfggggiigiifggfifiiiigi",
        (
            (1, 11),
            (1, 17),
            (1, 16),
            (2, 25),
            (4, 27),
            (3, 26),
            (10, 33),
            (7, 30),
            (14, 37),
            (19, 42),
            (19, 42),
            (23, 46),
            (27, 50),
            (27, 50),
            (30, 53),
            (32, 55),
            (33, 56),
            (40, 63),
            (41, 64),
            (43, 66),
            (47, 70),
            (49, 72),
            (57, 80),
            (57, 80),
            (58, 81),
            (63, 86),
            (68, 91),
            (69, 92),
            (69, 92),
            (73, 94),
            (75, 94),
            (81, 94),
        ),
        run_limit=2,
        cleanup=(("france", "germany", 4),),
    ),
    "warehouse": Shift(
        24,
        (6, 6, 6),
        (),
        "052245330251443401143352431052120510",
        "ggfiiggffiigggiigiggfgfifggfgiffffif",
        (
            (1, 17),
            (1, 22),
            (1, 19),
            (1, 24),
            (2, 26),
            (9, 33),
            (10, 34),
            (11, 35),
            (16, 40),
            (18, 42),
            (20, 44),
            (21, 45),
            (28, 52),
            (28, 52),
            (32, 56),
            (33, 57),
            (35, 59),
            (42, 66),
            (43, 67),
            (47, 71),
            (49, 73),
            (55, 79),
            (58, 82),
            (56, 80),
            (61, 85),
            (60, 84),
            (63, 87),
            (68, 92),
            (71, 95),
            (77, 101),
            (78, 102),
            (77, 101),
            (86, 110),
            (84, 108),
            (88, 110),
            (91, 110),
        ),
        run_limit=2,
        cleanup=(("italy", "france", 4), ("france", "germany", 4)),
    ),
    "nightshift": Shift(
        24,
        (6, 6, 5),
        (("italy", 32, 35), ("germany", 67, 71)),
        "133004554412003355025412145221043312",
        "fgiiiiggigifgfgigiiigiifgiggiiifgiig",
        (
            (1, 18),
            (1, 18),
            (1, 21),
            (3, 26),
            (5, 28),
            (8, 31),
            (13, 36),
            (16, 39),
            (16, 39),
            (17, 40),
            (21, 44),
            (25, 48),
            (26, 49),
            (32, 55),
            (35, 58),
            (36, 59),
            (38, 61),
            (42, 65),
            (45, 68),
            (49, 72),
            (54, 77),
            (57, 80),
            (58, 81),
            (58, 81),
            (66, 89),
            (67, 90),
            (68, 91),
            (73, 96),
            (78, 101),
            (82, 105),
            (83, 106),
            (82, 105),
            (89, 112),
            (89, 112),
            (94, 114),
            (97, 114),
        ),
        run_limit=2,
        cleanup=(("france", "germany", 4), ("germany", "italy", 4)),
    ),
    "airbridge": Shift(
        25,
        (7, 6, 6),
        (("germany", 12, 16), ("italy", 30, 35), ("france", 56, 62), ("germany", 76, 82)),
        "111032350522103232424451554003504413",
        "ifgfifigigggiffifgggiiiiifggiiggfggi",
        (
            (1, 17),
            (1, 22),
            (1, 19),
            (4, 28),
            (6, 30),
            (8, 32),
            (12, 36),
            (15, 39),
            (17, 41),
            (19, 43),
            (21, 45),
            (23, 47),
            (26, 50),
            (30, 54),
            (32, 56),
            (35, 59),
            (39, 63),
            (45, 69),
            (44, 68),
            (53, 77),
            (51, 75),
            (59, 83),
            (62, 86),
            (61, 85),
            (63, 87),
            (67, 91),
            (69, 93),
            (77, 101),
            (80, 104),
            (82, 106),
            (81, 105),
            (87, 111),
            (89, 112),
            (96, 112),
            (94, 112),
            (100, 112),
        ),
        run_limit=2,
        cleanup=(("germany", "italy", 4), ("italy", "france", 4), ("france", "germany", 4)),
    ),
    "lastcall": Shift(
        24,
        (7, 5, 6),
        (
            ("italy", 18, 24),
            ("germany", 31, 34),
            ("france", 49, 56),
            ("germany", 67, 70),
            ("italy", 71, 77),
            ("france", 97, 102),
        ),
        "131220143452454520310420531203415053",
        "figgffigfgggggigiggifggigffgggiiiggi",
        (
            (1, 18),
            (1, 21),
            (1, 21),
            (3, 28),
            (6, 31),
            (5, 30),
            (13, 38),
            (11, 36),
            (18, 43),
            (19, 44),
            (22, 47),
            (26, 51),
            (29, 54),
            (30, 55),
            (38, 63),
            (36, 61),
            (44, 69),
            (48, 73),
            (49, 74),
            (49, 74),
            (56, 81),
            (55, 80),
            (59, 84),
            (68, 93),
            (68, 93),
            (72, 97),
            (74, 99),
            (79, 104),
            (81, 106),
            (81, 106),
            (89, 114),
            (92, 114),
            (91, 114),
            (96, 114),
            (99, 114),
            (100, 114),
        ),
        run_limit=2,
        cleanup=(("italy", "france", 5), ("france", "germany", 4)),
    ),
}


DOCKS = ("france", "germany", "italy")
ACTIONS = list(DOCKS) + [p + str(i) for p in ("rack", "pick") for i in range(6)]


def survey_status(actions):
    if type(actions) is not list:
        raise ValueError("Invalid survey log")
    seen, ready = {0}, False
    for action in actions:
        if ready or type(action) is not str or action not in ACTIONS:
            raise ValueError("Invalid survey action")
        if action.startswith("rack"):
            seen.add(int(action[4:]))
            ready = len(seen) == 6 and action == "rack0"
    return sorted(seen), ready


def violation(shift, switches, deliveries):
    if switches > shift.switch_limit:
        return "rack limit"
    previous = {}
    last_dock, last_rack, run = None, None, 0
    for order, tick in deliveries:
        dock = shift.docks[order]
        rack = shift.racks[order]
        run = run + 1 if rack == last_rack else 1
        if shift.run_limit and run > shift.run_limit:
            return "rack streak"
        for origin, target, gap in shift.cleanup:
            if origin[0] == last_dock and target[0] == dock and tick - previous[last_dock] < gap:
                return "dock cleanup"
        last_dock, last_rack = dock, rack
        start, stop = shift.windows[order]
        if not start <= tick <= stop:
            return "departure window"
        if dock in previous and tick - previous[dock] < shift.gaps["fgi".index(dock)]:
            return "dock spacing"
        if any(name[0] == dock and a <= tick <= b for name, a, b in shift.closures):
            return "dock closed"
        previous[dock] = tick
    return None


def qualifies(s, family):
    _, level, score = TARGETS[family]
    if s["done"] != 4 * level or s["score"] < score:
        return False
    return family not in SHIFTS or violation(SHIFTS[family], s["switches"], s["deliveries"]) is None


def after_dispatch(reachable, pickup, spare, switches):
    # A parcel stays in hand while changing racks. The rack at dispatch may
    # already be the next pickup rack. Track all feasible (rack, moves) pairs.
    result = set()
    for start, used in reachable:
        upper = min(spare, switches - used)
        for end in "012345":
            minimum = int(start != pickup) + int(pickup != end)
            for count in range(minimum, upper + 1):
                # Any rack can be focused directly. With six racks a longer
                # detour always exists except for a one-move round trip.
                if count == 1 and minimum == 0:
                    continue
                result.add((end, used + count))
    return result


def validate_schedule(shift, m, steps):
    log, switches = m["deliveries"], m["switches"]
    if type(switches) is not int or type(log) is not list or len(log) != m["done"]:
        raise ValueError("Invalid dispatch log")
    penalties = (20 * m["done"] - m["score"]) // 10
    if not 0 <= switches <= steps - 2 * len(log) - penalties:
        raise ValueError("Invalid rack or step accounting")
    remaining = list(range(m["total"]))
    reachable = {("0", 0)}
    last_tick = 0
    for entry in log:
        if type(entry) is not list or len(entry) != 2 or any(type(x) is not int for x in entry):
            raise ValueError("Invalid dispatch event")
        order, tick = entry
        if order not in remaining[:4]:
            raise ValueError("Unavailable order")
        remaining.remove(order)
        spare = tick - last_tick - 2  # Reserve one pick and one successful dock click.
        if spare < 0 or tick > steps:
            raise ValueError("Impossible dispatch time")
        reachable = after_dispatch(reachable, shift.racks[order], spare, switches)
        if not reachable:
            raise ValueError("Impossible rack itinerary")
        last_tick = tick

    # A wrong dock click needs a held parcel. Unused actions in completed
    # intervals can be spent after picking. Any further penalties after the
    # last dispatch require a fresh pick, including in a zero-delivery run.
    tail = steps - last_tick
    if tail and not remaining:
        raise ValueError("Actions after completion")
    for _, used in reachable:
        tail_free = tail - (switches - used)
        earlier_free = last_tick - 2 * len(log) - used
        if tail_free >= 0 and penalties <= earlier_free + max(0, tail_free - 1):
            return
    raise ValueError("Invalid rack or step accounting")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    steps = final["steps"]
    if TARGETS[family][1] >= 4:
        _, ready = survey_status(metrics["survey"])
        steps -= len(metrics["survey"])
        if (
            steps < 0
            or not ready
            and (steps or metrics["score"] or metrics["done"] or metrics["switches"])
        ):
            raise ValueError("Dispatch before survey completion")
    if (
        metrics["family"] != family
        or type(metrics["win"]) is not int
        or any(type(metrics[k]) is not int for k in ("done", "total", "seconds", "score"))
    ):
        raise ValueError("Invalid dock outcome: shift or completion status")
    if (
        metrics["total"] != 4 * TARGETS[family][1]
        or not 0 <= metrics["done"] <= metrics["total"]
        or metrics["done"] * 2 > steps
    ):
        raise ValueError("Invalid dock outcome: number of deliveries")
    if (
        metrics["score"] > metrics["done"] * 20
        or metrics["score"] % 10
        or metrics["seconds"] != 120 - steps + int(metrics["done"] == metrics["total"])
    ):
        raise ValueError("Invalid dock outcome")
    if family in SHIFTS:
        validate_schedule(SHIFTS[family], metrics, steps)
    won = qualifies(metrics, family)
    if (
        metrics["win"] != int(won)
        or final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (metrics["done"] == metrics["total"] or metrics["seconds"] == 0)
    ):
        raise ValueError("Invalid dock verdict")
