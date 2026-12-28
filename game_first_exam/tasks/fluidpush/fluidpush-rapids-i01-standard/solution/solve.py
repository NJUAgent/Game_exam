"""Follow the opening route, then guide the front of the flow to the exit."""
import json
import math
from pathlib import Path

from game_client import GameClient


def steer(view):
    # Only one green sample needs to touch the exit. Track the leading group
    # so that particles left behind a wall do not pull the aim off course.
    goal = view["goal"]
    front = sorted(view["pixels"], key=lambda point: math.dist(point, goal))[:6]
    x, y = (round(sum(axis) / len(axis)) for axis in zip(*front))
    angle = math.atan2(goal[1] - y, goal[0] - x)
    dx, dy = round(70 * math.cos(angle)), round(70 * math.sin(angle))
    return f"{x - dx},{y - dy},{dx},{dy}"


game = GameClient()
state = game.observe()
route = json.loads(Path(__file__).with_name("route.json").read_text())
while not state["done"]:
    step = state["step"]
    move = route[step] if step < len(route) else steer(state["observation"])
    state = game.step(move, expected_step=step)
