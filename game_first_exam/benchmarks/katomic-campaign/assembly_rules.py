"""Score the final assembly relative to the frozen opening, independently of path length."""
from collections import Counter


def pieces(rows):
    return {(x, y): symbol for y, row in enumerate(rows)
            for x, symbol in enumerate(row) if symbol not in "#."}


def pairs(atoms):
    # Four forward offsets enumerate each eight-neighbour pair once.
    return Counter((symbol, other, dx, dy) for (x, y), symbol in atoms.items()
                   for dx, dy in ((1, 0), (-1, 1), (0, 1), (1, 1))
                   if (other := atoms.get((x + dx, y + dy))) is not None)


def assembly(opening, board, solved):
    start, target = opening["board"], opening["target"]
    goal = pieces(target)
    links = pairs(goal)
    placements = [{(x + col, y + row): symbol for (x, y), symbol in goal.items()}
                  for row in range(len(start) - len(target) + 1)
                  for col in range(len(start[0]) - len(target[0]) + 1)
                  if all(start[y + row][x + col] != "#" for x, y in goal)]

    def counts(atoms):
        positions = max(len(atoms.items() & placement.items()) for placement in placements)
        return positions, (pairs(atoms) & links).total()

    initial, current = pieces(start), pieces(board)
    if (Counter(current.values()) != Counter(initial.values())
            or [[c == "#" for c in row] for row in board] != [[c == "#" for c in row] for row in start]):
        raise ValueError("inconsistent KAtomic board")
    p0, b0 = counts(initial)
    p, b = counts(current)
    if solved != (p == len(goal)):
        raise ValueError("native completion disagrees with assembly")
    position = 40 * max(0, p - p0) / (len(goal) - p0)
    adjacency = 40 * max(0, b - b0) / (links.total() - b0)
    return {"matched_positions": p, "matched_pairs": b, "position_score": position,
            "pair_score": adjacency, "assembly_score": round(position + adjacency + 20 * solved, 6)}
