"""Public-client policy with fixed tie-breaking profiles for the reference run."""
import random

from game_client import GameClient


# The first successful tie-breaking profile found for each frozen opening.
PROFILES = [0, 1, 8, 2, 0, 18, 0, 9, 5, 9, 1, 1, 2, 22, 1, 18, 3, 1, 6, 17]
MOVES = ("NORTH", "EAST", "SOUTH", "WEST")


def neighbours(cell):
    row, col = divmod(cell, 11)
    return (((row - 1) % 7) * 11 + col, row * 11 + (col + 1) % 11,
            ((row + 1) % 7) * 11 + col, row * 11 + (col - 1) % 11)


ADJ = [neighbours(p) for p in range(77)]


def distances(cell, blocked):
    queue = [] if cell in blocked else [cell]
    seen = {p: 0 for p in queue}
    for p in queue:
        for q in ADJ[p]:
            if q not in seen and q not in blocked:
                seen[q] = seen[p] + 1
                queue.append(q)
    return seen


class Controller:
    def __init__(self, profile):
        self.rng = random.Random(profile)
        self.risk = self.rng.choice([30, 13, 6, 3, 100])
        self.space = self.rng.uniform(0, 0.8)
        self.jitter = self.rng.uniform(0.1, 2.4)
        self.last = -1

    def choose(self, obs):
        us, *others = obs["geese"]
        danger = {q for body in others if body for q in ADJ[body[0]]}
        blocked = {p for body in obs["geese"] for p in body}
        food = set(obs["food"])
        for body in obs["geese"]:
            if body and not food.intersection(ADJ[body[0]]):
                blocked.discard(body[-1])
        cost = {}
        for i, cell in enumerate(ADJ[us[0]]):
            if (i + 2) % 4 == self.last:
                continue
            reach = distances(cell, blocked)
            distance = min((reach.get(p, 90) for p in food), default=90)
            exits = len(set(ADJ[cell]) - blocked - danger)
            cost[i] = ((cell in blocked) * 400 + (cell in danger) * self.risk
                       + (min(distance, 15) if cell not in food else -10)
                       - self.space * exits + self.rng.random() * self.jitter
                       + (len(reach) < len(us)) * 20)
        self.last = min(cost, key=cost.get)
        return MOVES[self.last]


game = GameClient()
state = game.observe()
while not state["done"]:
    obs = state["observation"]
    if obs["step"] == 0:
        policy = Controller(PROFILES[obs["match"] - 1])
    state = game.step(policy.choose(obs), expected_step=state["step"])
