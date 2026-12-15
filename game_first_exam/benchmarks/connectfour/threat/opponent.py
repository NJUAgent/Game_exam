"""Threat-aware search players. The simulator and replay verifier share this file."""

from functools import lru_cache


OPENINGS = (3, 2, 4)
DEPTHS = {'search-seven': 7, 'search-nine': 9, 'search-ten': 10}
ORDER = (3, 2, 4, 1, 5, 0, 6)
# Six cells and a gap in each 7-bit column. Bit zero is the bottom-left cell.
BOTTOM = sum(1 << (7 * c) for c in range(7))
BOARD = BOTTOM * 63
WIN = 1_000_000


def opponents(instance):
    if instance["opponent_policy"] not in DEPTHS:
        raise ValueError("Unknown threat-search policy")
    return [instance["opponent_policy"]] * len(OPENINGS)


def bitboards(board):
    sides = [0, 0, 0]
    for i, player in enumerate(board):
        if player:
            row, col = divmod(i, 7)
            sides[player] |= 1 << (7 * col + 5 - row)
    return sides


def threats(side, free):
    """Vacancies that complete a line, whether supported yet or not."""
    result = 0
    for d in (1, 6, 7, 8):
        before = side << d
        after = side >> d
        result |= before & (side << (2 * d)) & ((side << (3 * d)) | after)
        result |= after & (side >> (2 * d)) & ((side >> (3 * d)) | before)
    return result & free


def winning_move(board, column, player):
    sides = bitboards(board)
    legal = (sides[1] | sides[2]) + BOTTOM
    return bool(threats(sides[player], legal & BOARD) & (63 << (column * 7)))


@lru_cache(maxsize=32768)
def score(side, other):
    empty = BOARD ^ (side | other)
    legal = ((side | other) + BOTTOM) & BOARD
    mine, theirs = threats(side, empty), threats(other, empty)
    if mine & legal:
        return WIN - 1
    if (theirs & legal).bit_count() >= 2:
        return -WIN + 2
    # Red has first move. Odd rows (bottom is 1) favor Red and even rows favor Yellow.
    parity = BOTTOM * (21 if side.bit_count() == other.bit_count() else 42)
    pressure = 12 * (mine.bit_count() - theirs.bit_count())
    pressure += 9 * ((mine & parity).bit_count() - (theirs & ~parity).bit_count())
    center = sum(w * (((side >> (7 * c)) & 63).bit_count()
                      - ((other >> (7 * c)) & 63).bit_count())
                 for c, w in enumerate((0, 1, 2, 4, 2, 1, 0)))
    return pressure + center


def search(side, other, depth, alpha, beta, cache):
    legal = ((side | other) + BOTTOM) & BOARD
    if not legal:
        return 0, None
    if depth == 0:
        return score(side, other), None
    # In a single search the number of discs fixes the depth. Cache exact
    # results and valid one-sided bounds, including the move that proved them.
    key = side, other
    prior = cache.get(key)
    if prior:
        value, move, bound = prior
        if not bound or (bound > 0 and value >= beta) or (bound < 0 and value <= alpha):
            return value, move
    win = threats(side, legal)
    if win:
        return WIN + depth, next(c for c in ORDER if win & (63 << (7 * c)))
    forced = threats(other, legal)
    if forced.bit_count() > 1:
        return -WIN - depth + 1, next(c for c in ORDER if forced & (63 << (7 * c)))
    candidates = forced or legal
    value, move = -2 * WIN, None
    lower = alpha
    for c in ORDER:
        bit = candidates & (63 << (7 * c))
        if bit:
            trial = -search(other, side | bit, depth - 1, -beta, -alpha, cache)[0]
            if trial > value:
                value, move = trial, c
                alpha = max(alpha, trial)
            if alpha >= beta:
                break
    if len(cache) < 100_000:
        cache[key] = value, move, 1 if value >= beta else -1 if value <= lower else 0
    return value, move


def reply(board, legal, instance):
    if board.count(1) == 1 and 2 not in board:
        return OPENINGS[instance["game_index"]]
    _, red, yellow = bitboards(board)
    depth = DEPTHS[instance["opponent_policy"]]
    return search(yellow, red, depth, -2 * WIN, 2 * WIN, {})[1]
