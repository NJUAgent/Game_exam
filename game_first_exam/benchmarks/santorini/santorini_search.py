"""Bounded alpha-beta for the fixed opponent. The live match uses the native engine."""

NEIGHBORS = tuple(
    tuple(x * 5 + y for x in range(max(0, r - 1), min(r + 2, 5))
          for y in range(max(0, c - 1), min(c + 2, 5)) if (x, y) != (r, c))
    for r in range(5) for c in range(5)
)
WIN = 10_000


def search_position(board):
    return (tuple(level for row in board.board for level in row),
            tuple(r * 5 + c for r, c in (pawn.pos for pawn in board.pawns)),
            board.pawn_turn - 1)


def moves(heights, workers, worker):
    start = workers[worker]
    return [pos for pos in NEIGHBORS[start]
            if pos not in workers and heights[pos] != 4 and heights[pos] <= heights[start] + 1]


def choices(heights, workers, worker):
    for move in moves(heights, workers, worker):
        moved = (*workers[:worker], move, *workers[worker + 1:])
        for build in NEIGHBORS[move]:
            if heights[build] != 4 and build not in moved:
                yield (move, build), (heights[:build] + (heights[build] + 1,) + heights[build + 1:],
                                      moved, (worker + 1) % 4)


def evaluate(heights, workers, worker):
    result = 0
    for owner, square in enumerate(workers):
        level = heights[square]
        destinations = moves(heights, workers, owner)
        # Mobility matters for both workers, including the one acting after the next reply.
        quality = 12 * level + 3 * len(destinations) - 25 * (not destinations)
        quality += sum(heights[pos] * 2 + 7 * (heights[pos] > level) for pos in destinations)
        quality += 24 * any(heights[pos] == 3 for pos in destinations)
        result += quality if (owner - worker) % 2 == 0 else -quality
    return result


def choose_one_ply(board, rng):
    """The entry task uses the original height-and-mobility policy."""
    position = search_position(board)
    heights = position[0]
    scores = {}
    for action, child in choices(*position):
        if heights[action[0]] == 3 or not moves(*child):
            scores[action] = WIN
            continue
        levels, workers, next_worker = child
        score = 0
        for owner, square in enumerate(workers):
            level = levels[square]
            quality = 8 * level + sum(
                1 + levels[pos] + 5 * (levels[pos] > level) for pos in moves(levels, workers, owner))
            score += quality if (owner - next_worker) % 2 else -quality
        scores[action] = score
    best = max(scores.values())
    return rng.choice(sorted(action for action, score in scores.items() if score == best))


def ranked(position):
    heights = position[0]
    rows = []
    for action, child in choices(*position):
        if heights[action[0]] == 3 or not moves(*child):
            score = WIN
        else:
            score = -evaluate(*child)
        rows.append((score, action, child))
    return sorted(rows, key=lambda row: (-row[0], row[1]))


def choose(board, depth, budget, rng, width=16):
    """Keep the deepest completed search. Node budgets keep per-move cost deterministic."""
    position = search_position(board)
    candidates = ranked(position)
    if candidates[0][0] == WIN:
        return rng.choice([action for score, action, _ in candidates if score == WIN])
    nodes = 0
    preferred = candidates[0][1]

    def negamax(node, remaining, alpha, beta):
        nonlocal nodes
        nodes += 1
        if nodes >= budget:
            raise SearchBudget
        heights, workers, worker = node
        destinations = moves(*node)
        if not destinations:
            return -WIN
        if any(heights[pos] == 3 for pos in destinations):
            return WIN
        if remaining == 0:
            return evaluate(heights, workers, worker)
        best = -WIN
        for hint, _, child in ranked(node)[:width]:
            score = WIN if hint == WIN else -negamax(child, remaining - 1, -beta, -alpha)
            best = max(best, score)
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best

    for horizon in range(1, depth + 1):
        ordered = sorted(candidates, key=lambda row: row[1] != preferred)
        best = -WIN - 1
        try:
            for _, action, child in ordered:  # The root considers every legal play.
                score = -negamax(child, horizon - 1, -WIN - 1, -best)
                if score > best:
                    best, next_preferred = score, action
        except SearchBudget:
            break
        preferred = next_preferred
        if best == WIN:
            break
    return preferred


class SearchBudget(Exception):
    pass
