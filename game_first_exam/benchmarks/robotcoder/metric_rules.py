"""Check program size, execution limits and completed levels for the selected course."""

# Native map indices 0 through 2 are tutorials. The first map requires deliveries only.
LEVELS = {
    "parcel": (3,),
    "pair": (5,),
    "stairs": (19,),
    "rows": (3, 6),
    "shelves": (4, 8),
    "cluster": (6, 7),
    "square": (19, 9),
    "circuit": (4, 9, 10),
    "tower": (8, 20),
    "fullsquare": (3, 7, 11),
    "corridor": (4, 14, 15),
    "race": (19, 22),
    "detour": (4, 14, 18),
    "spiral": (3, 16, 17),
    "loop": (6, 12, 13),
    "clock": (8, 11, 21),
    "crazy": (3, 23),
}

# Source symbols, interpreter ticks and loop openers per board.
OPENING = {
    3: (15, 14, 0),
    4: (10, 12, 0),
    5: (10, 20, 1),
    6: (16, 27, 1),
    8: (11, 32, 1),
    19: (8, 26, 1),
}

RETURN = {
    6: (22, 36, 2),
    7: (13, 52, 1),
    8: (19, 54, 3),
    9: (14, 50, 1),
    10: (13, 56, 1),
    11: (20, 80, 1),
    12: (16, 64, 1),
    13: (45, 124, 5),
    14: (29, 52, 3),
    15: (33, 78, 4),
    16: (44, 74, 3),
    17: (44, 70, 4),
    18: (70, 96, 5),
    20: (48, 70, 3),
    21: (18, 160, 3),
    22: (71, 174, 8),
    23: (230, 326, 9),
}

TARGETS = {
    3: 1,
    4: 1,
    5: 2,
    6: 3,
    7: 4,
    8: 5,
    9: 4,
    10: 4,
    11: 12,
    12: 4,
    13: 4,
    14: 1,
    15: 1,
    16: 2,
    17: 2,
    18: 3,
    19: 1,
    20: 5,
    21: 12,
    22: 4,
    23: 20,
}
SYMBOLS = "<>_,.23456789)"


def ticks(program):
    """Derive full execution cost without unrolling loops. None denotes a syntax error."""
    total, stack = 0, []
    for token in program:
        if token in "23456789":
            stack.append((total, int(token)))
            total = 0
        elif token == ")":
            if not stack:
                return None
            previous, count = stack.pop()
            total = previous + count * (total + 2)
        else:
            total += 1
    return None if stack else total


def limits(level, stage):
    return (OPENING if stage == 0 else RETURN)[level]


def fits(level, stage, run):
    size, cost, loops = limits(level, stage)
    program = run["program"]
    executed = run["executed"]
    if stage and run["robot"] != run["start"]:
        return False
    return len(program) <= size and executed <= cost and sum(c.isdigit() for c in program) <= loops


def valid_code(text):
    return type(text) is str and all(c in SYMBOLS for c in text)


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    levels = LEVELS[family]
    runs = metrics["runs"]
    queue = metrics["queue"]
    if (
        metrics["family"] != family
        or type(metrics["win"]) is not int
        or not valid_code(queue)
        or type(runs) is not list
        or len(runs) > len(levels)
    ):
        raise ValueError("Invalid execution summary")
    steps = len(queue)
    passed = 0
    for stage, (level, record) in enumerate(zip(levels, runs)):
        program = record["program"]
        grid = record["grid"]
        count = record["executed"]
        crashed = record["crashed"]
        if (
            type(record["level"]) is not int
            or record["level"] != level
            or type(count) is not int
            or not 0 <= count <= 1024
            or type(crashed) is not bool
            or not valid_code(program)
        ):
            raise ValueError("Invalid map evidence: level or program execution")
        if (
            type(grid) is not list
            or not grid
            or not all(
                type(row) is str
                and row
                and len(row) == len(grid[0])
                and all(c in "_FGabcdeABCDE" for c in row)
                for row in grid
            )
        ):
            raise ValueError("Invalid map evidence")
        for key in ("start", "robot"):
            pose = record[key]
            if (
                type(pose) is not list
                or len(pose) != 3
                or not all(type(v) is int for v in pose)
                or not 0 <= pose[0] < len(grid[0])
                or not 0 <= pose[1] < len(grid)
                or not 0 <= pose[2] <= 3
            ):
                raise ValueError("Invalid robot pose")
        steps += len(program) + 1
        board = "".join(grid)
        pending = sum(c in "ABCDE" for c in board)
        delivered = board.count("G")
        expected = ticks(program)
        if (
            pending + delivered != TARGETS[level]
            or 2 * delivered > count
            or (not crashed and count != expected)
            or (crashed and expected is None and count != 0)
            or (crashed and expected is not None and not 1 <= count <= expected)
        ):
            raise ValueError("Inconsistent execution cost or delivery count")
        if not crashed and not pending and fits(level, stage, record):
            passed += 1
        elif passed + 1 != len(runs):
            raise ValueError("Execution continued after a failed map")
    won = passed == len(levels)
    ended = won or passed < len(runs)
    if (
        steps != final["steps"]
        or (ended and queue)
        or passed != metrics["cleared"]
        or type(metrics["cleared"]) is not int
    ):
        raise ValueError(
            "Inconsistent program or episode summary: program length or completed maps"
        )
    if (
        metrics["win"] != int(won)
        or final["success"] != won
        or final["return"] != int(won)
        or final["terminated"] != ended
        or final["truncated"]
    ):
        raise ValueError("Inconsistent program or episode summary")
