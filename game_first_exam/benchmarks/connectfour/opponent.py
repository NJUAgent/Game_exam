"""A deterministic opponent that takes wins, blocks threats, then plays a seeded move."""

import hashlib
import json


ROWS, COLUMNS = 6, 7


def winning_move(board, column, player):
    """Check a proposed drop on the native, row-major PettingZoo board."""
    row = next((r for r in range(ROWS - 1, -1, -1) if board[r * COLUMNS + column] == 0), None)
    if row is None:
        return False

    def occupied(r, c):
        return (r, c) == (row, column) or (
            0 <= r < ROWS and 0 <= c < COLUMNS and board[r * COLUMNS + c] == player
        )

    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        count = 1
        for sign in (-1, 1):
            r, c = row + sign * dr, column + sign * dc
            while occupied(r, c):
                count += 1
                r += sign * dr
                c += sign * dc
        if count >= 4:
            return True
    return False


def choose(board, legal, seed):
    """Return a legal column; same board and seed always yield the same answer."""
    legal = sorted(int(column) for column in legal)
    if not legal:
        raise ValueError("Cannot choose from a full board")
    for player in (2, 1):
        for column in legal:
            if winning_move(board, column, player):
                return column
    encoded = json.dumps([seed, board], separators=(",", ":")).encode()
    index = int.from_bytes(hashlib.sha256(encoded).digest(), "big") % len(legal)
    return legal[index]

# Seven bits per column, with a sentinel above the six playable cells.
ORDER = (3, 2, 4, 1, 5, 0, 6)


def four(bits):
    for stride in (1, 6, 7, 8):
        aligned = bits & (bits >> stride)
        if aligned & (aligned >> (2 * stride)):
            return True
    return False


def evaluate(own, other):
    return sum(weight * (((own >> (7 * c)) & 63).bit_count()
                         - ((other >> (7 * c)) & 63).bit_count())
               for c, weight in enumerate((1, 2, 3, 5, 3, 2, 1)))


def search(own, other, depth, alpha, beta):
    occupied = own | other
    if depth == 0:
        return evaluate(own, other), None
    best, choice = -10000, None
    for column in ORDER:
        bit = (occupied + (1 << (7 * column))) & (63 << (7 * column))
        if not bit:
            continue
        if four(own | bit):
            return 1000 + depth, column
        score = -search(other, own | bit, depth - 1, -beta, -alpha)[0]
        if score > best:
            best, choice = score, column
            alpha = max(alpha, best)
        if alpha >= beta:
            break
    return (best, choice) if choice is not None else (0, None)


# Three legal book replies. The agent plays Red from an empty board each time.
OPENINGS = (3, 2, 4)


def opponents(instance):
    return [instance["opponent_policy"]] * len(OPENINGS)


def reply(board, legal, instance):
    if board.count(1) == 1 and 2 not in board:
        return OPENINGS[instance["game_index"]]
    if instance["opponent_policy"] == "block-win-hash-v1":
        return choose(board, legal, instance["opponent_seed"])
    depth = {"search-four": 4, "search-seven": 7, "search-nine": 9, "search-ten": 10}[instance["opponent_policy"]]
    sides = [0, 0, 0]
    for index, token in enumerate(board):
        row, col = divmod(index, 7)
        if token:
            sides[token] |= 1 << (7 * col + 5 - row)
    return search(sides[2], sides[1], depth, -10000, 10000)[1]
