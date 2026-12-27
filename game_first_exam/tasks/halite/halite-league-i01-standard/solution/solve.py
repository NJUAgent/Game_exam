"""One fleet planner with a fixed fleet cap per player count."""
import json

from game_client import GameClient

ACTIONS = ("", "EAST", "WEST", "SOUTH", "NORTH")
SIZE = 21


def distance(a, b):
    dx = abs(a % SIZE - b % SIZE)
    dy = abs(a // SIZE - b // SIZE)
    return min(dx, SIZE - dx) + min(dy, SIZE - dy)


def cells(p):
    y, x = divmod(p, SIZE)
    return (p, y * SIZE + (x + 1) % SIZE, y * SIZE + (x - 1) % SIZE,
            ((y + 1) % SIZE) * SIZE + x, ((y - 1) % SIZE) * SIZE + x)


BOARD = range(SIZE ** 2)
ADJ = [cells(p) for p in BOARD]
DISTANCE = [[distance(a, b) for b in BOARD] for a in BOARD]


def policy(obs):
    limit = 14 if len(obs["players"]) == 2 else 10
    bank, yards, ships = obs["players"][0]
    turn = obs["step"]
    if not yards:
        return json.dumps({next(iter(ships)): "CONVERT"}) if ships else "{}"

    yard, home = next(iter(yards.items()))
    enemies = {q for _, _, units in obs["players"][1:] for pos, _ in units.values() for q in ADJ[pos]}
    moves, taken, targets = {}, set(), set()
    h = obs["halite"]
    # Reserve safe destinations for loaded ships first.
    for uid, (pos, cargo) in sorted(ships.items(), key=lambda item: -item[1][1]):
        dist, home_dist = DISTANCE[pos], DISTANCE[home]
        if cargo >= 620 or (turn + dist[home] + min(8, len(ships)) >= 119 and cargo):
            target = home
        else:
            target = max((v for v in BOARD if v not in targets and v not in enemies),
                         key=lambda v: h[v] / (1 + dist[v] + 0.15 * home_dist[v]))
            targets.add(target)

        def penalty(q):
            return q in enemies, DISTANCE[q][target], q == home and target != home, -h[q]

        free = [q for q in ADJ[pos] if q not in taken]
        dest = min(free or ADJ[pos], key=penalty)
        taken.add(dest)
        if pos != dest:
            moves[uid] = ACTIONS[ADJ[pos].index(dest)]
    if home not in taken and home not in enemies and bank >= 500 and len(ships) < limit and turn < 70:
        moves[yard] = "SPAWN"
    return json.dumps(moves)


if __name__ == "__main__":
    game = GameClient()
    state = game.observe()
    while not state["done"]:
        state = game.step(policy(state["observation"]), state["step"])
