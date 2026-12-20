from collections import defaultdict, deque

from game_client import GameClient


def route(edges, start, goal):
    queue = deque([tuple(start)])
    commands = {tuple(start): ""}
    while queue:
        here = queue.popleft()
        if list(here[:2]) == goal:
            return commands[here]
        for move, dest in edges[here]:
            if dest not in commands:
                commands[dest] = commands[here] + str(move)
                queue.append(dest)
    raise ValueError("No route")


def plan(spec, obs):
    edges = defaultdict(list)
    for row, col, direction, action, nr, nc, nd in spec["edges"]:
        edges[row, col, direction].append((action, (nr, nc, nd)))
    return [list(route(edges, t["start"], t["goal"])) for t in obs["trains"]]


def dispatch(paths, obs):
    orders = []
    for path, train in zip(paths, obs["trains"]):
        if train["position"] and path:
            orders.append(path.pop(0))
        else:
            orders.append("2")
    return "".join(orders)


if __name__ == "__main__":
    game = GameClient()
    state = game.observe()
    paths = plan(game.spec(), state["observation"])
    while not state["done"]:
        action = dispatch(paths, state["observation"])
        state = game.step(action, state["step"])
