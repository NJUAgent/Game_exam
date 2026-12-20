"""Three reproducible fleet policies. Each seat acts on the same pre-turn board."""
from functools import lru_cache

from instance_schema import TURNS

# Tier: duel and four-player fleet caps, cargo threshold, radius, return cost.
PROFILES = {3: (6, 4, 380, 8, .15), 4: (9, 6, 450, 12, .25), 5: (12, 8, 510, 20, .35)}
MOVES = ("", "EAST", "WEST", "SOUTH", "NORTH")
SIZE = 21


def neighbors(pos):
    r, x = divmod(pos, SIZE)
    return (pos, r * SIZE + (x + 1) % SIZE, r * SIZE + (x - 1) % SIZE,
            (pos + SIZE) % (SIZE ** 2), (pos - SIZE) % (SIZE ** 2))


@lru_cache(maxsize=SIZE ** 2)
def distances(pos):
    row, col = divmod(pos, SIZE)
    def wrap(d):
        return min(d, SIZE - d)
    return tuple(wrap(abs(row - q // SIZE)) + wrap(abs(col - q % SIZE))
                 for q in range(SIZE ** 2))


def bot(obs, seat, tier):
    duel, four, threshold, radius, cost = PROFILES[tier]
    limit = duel if len(obs["players"]) == 2 else four
    bank, yards, ships = obs["players"][seat]
    if not yards:
        return {next(iter(ships)): "CONVERT"} if ships and bank >= 500 else {}
    yard, home = next(iter(yards.items()))
    left = TURNS - obs["step"]
    ore = obs["halite"]
    back = distances(home)
    danger = set()
    for i, (_, _, others) in enumerate(obs["players"]):
        if i != seat:
            for pos, _ in others.values():
                danger.update(neighbors(pos) if tier >= 4 else [pos])
    orders, taken, claims = {}, set(), set()
    for uid, (pos, cargo) in sorted(ships.items(), key=lambda s: -s[1][1]):
        near = distances(pos)
        if cargo >= threshold or (cargo and left <= back[pos] + (len(ships) if tier >= 4 else 1)):
            goal = home
        else:
            candidates = (q for q, d in enumerate(near) if d <= radius and q not in danger and q not in claims)
            goal = max(candidates, key=lambda q: ore[q] / (1 + near[q] + cost * back[q]), default=home)
            claims.add(goal)
        options = neighbors(pos)
        dest = min(options, key=lambda q: (q in taken, q in danger, distances(goal)[q],
                                           q == home and goal != home, -ore[q]))
        taken.add(dest)
        if dest != pos:
            orders[uid] = MOVES[options.index(dest)]
    if (len(ships) < limit and bank >= 500 and left > 50
            and home not in taken and home not in danger):
        orders[yard] = "SPAWN"
    return orders
