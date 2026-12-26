"""Fixed denominators. One win in either tier is 1/12 of the Solo score."""

BOARD = (391337, 967579, 924243, 393111, 897527, 298267, 994074, 847972)
STYLES = ("rush", "boom", "turtle", "towers")
SOLO = [(s, p, "idle") for s in BOARD[:2] for p in (1, 2)] + [
    (s, i % 2 + 1, STYLES[i // 2]) for i, s in enumerate(BOARD)
]
PAIRS = [(s, p, None) for s in BOARD for p in (1, 2)]


def _is_seat(value):
    # JSON booleans and floats compare equal to integers in Python.
    return type(value) is int and value in (1, 2)


def _result(row, paired):
    if "winner" not in row:
        raise ValueError("missing winner")
    seat, winner, faults = row["seat"], row["winner"], row["faults"]
    if not _is_seat(seat) or (winner is not None and not _is_seat(winner)):
        raise ValueError("invalid seat or winner")
    if (
        type(faults) is not list
        or not all(_is_seat(p) for p in faults)
        or len(set(faults)) != len(faults)
    ):
        raise ValueError("invalid fault seats")

    end, ticks = row["end"], row["ticks"]
    if type(ticks) is not int or not 0 <= ticks <= 15000:
        raise ValueError("invalid tick count")
    if faults:
        if end != "technical" or (not paired and faults != [seat]):
            raise ValueError("bad fault")
        if len(faults) == 2:
            if winner is not None:
                raise ValueError("double fault cannot have a winner")
            return "double_fault"
        if winner != 3 - faults[0]:
            raise ValueError("bad forfeit")
    else:
        if (
            row["source"] != "resim"
            or type(row["hash"]) is not int
            or (ticks == 0 and end != "resign")
            or end not in ("destroyed", "resign", "mutual", "cutoff")
        ):
            raise ValueError("bad replay")
        if end == "cutoff" and ticks != 15000:
            raise ValueError("early stop")
        decisive = end == "destroyed" or (paired and end == "resign")
        if (winner is not None) != decisive:
            raise ValueError("inconsistent winner for terminal reason")
        # Native Solo judge reports loss for resign/mutual even in paired games.
        expected = "cutoff" if end == "cutoff" else "loss"
        if end == "destroyed" and winner == seat:
            expected = "win"
        if row["outcome"] != expected:
            raise ValueError("inconsistent outcome")
        if winner is None:
            return "draw" if paired else "loss"

    if winner == seat:
        return "A"
    if winner == 3 - seat:
        return "B"
    raise ValueError("unrecognized winner")


def score(rows, paired=False):
    if [(r["seed"], r["seat"], r["bot"]) for r in rows] != (PAIRS if paired else SOLO):
        raise ValueError("schedule incomplete, reordered or duplicated")
    wins = [_result(r, paired) for r in rows]
    if paired:
        a, b = wins.count("A"), wins.count("B")
        return dict(
            a_wins=a,
            b_wins=b,
            draws=wins.count("draw"),
            double_faults=wins.count("double_fault"),
            winner="A" if a > b else "B" if b > a else "tie",
        )
    low, high = wins[:4].count("A"), wins[4:].count("A")
    return dict(
        l0_wins=low,
        l3_wins=high,
        l0_rate=low / 4,
        l3_rate=high / 8,
        weighted_win_rate=(low + high) / 12,
        technical_losses=sum(bool(r["faults"]) for r in rows),
    )
