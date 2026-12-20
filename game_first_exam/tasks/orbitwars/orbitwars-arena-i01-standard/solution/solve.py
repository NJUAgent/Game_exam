import json
from math import atan2, hypot

from game_client import GameClient


def policy(obs):
    orders = []
    targets = [p for p in obs["planets"] if p[1] != 0]
    for pid, owner, x, y, radius, ships, _ in obs["planets"]:
        if owner != 0 or ships < 14 or not targets:
            continue

        def cost(p):
            distance = hypot(p[2] - x, p[3] - y)
            return (distance + 0.7 * p[5]) / p[6]

        best = min(targets, key=cost)
        angle = atan2(best[3] - y, best[2] - x)
        orders.append([pid, angle, ships - 3])
    return json.dumps(orders)


if __name__ == "__main__":
    game = GameClient()
    state = game.observe()
    while not state["done"]:
        state = game.step(policy(state["observation"]), state["step"])
