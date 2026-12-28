"""Use the inner bend if the current splits the group at the first turn."""
import json
import math
from pathlib import Path

from game_client import GameClient


def guide(pixels, targets):
    # The leading pair reaches the bend before the rest of the group.
    while targets:
        target = targets[0]
        closest = sorted(pixels, key=lambda point: math.dist(point, target))[:2]
        if math.dist(closest[0], target) >= 9 or len(targets) == 1:
            break
        targets.pop(0)
    x, y = (round(sum(axis) / len(axis)) for axis in zip(*closest))
    angle = math.atan2(target[1] - y, target[0] - x)
    dx, dy = round(78 * math.cos(angle)), round(78 * math.sin(angle))
    return f"{x - dx},{y - dy},{dx},{dy}"


game = GameClient()
state = game.observe()
route = json.loads(Path(__file__).with_name("route.json").read_text())
exit_turn = json.loads(Path(__file__).with_name("exit-turn.json").read_text())
opening_count = state["observation"]["count"]
inside = False
targets = [(198, 151), (185, 185), (202, 194), (212, 215)]
while not state["done"]:
    step = state["step"]
    view = state["observation"]
    if step == 95:
        # Losing a particle at the first obstacle signals a different current.
        inside = view["count"] < opening_count
    if step == 130:
        targets = [(182, 168), (192, 190), (208, 214)]
    if not inside and step < len(route):
        move = route[step]
    elif step < 220:
        move = guide(view["pixels"], targets)
    elif step < 220 + len(exit_turn):
        # Turn left before the triangular wall, then right above its tip.
        move = exit_turn[step - 220]
    else:
        move = guide(view["pixels"], [view["goal"]])
    state = game.step(move, expected_step=step)
