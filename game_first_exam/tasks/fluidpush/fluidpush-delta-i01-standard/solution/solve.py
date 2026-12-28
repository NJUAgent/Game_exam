"""Follow the opening route, then steer the flow through the horizontal wrap."""
import json
import math
from pathlib import Path

from game_client import GameClient


def position(pixels, previous):
    # The particle cloud can straddle the left and right edges of the board.
    def unwrap(x):
        return previous + (x - previous + 128) % 256 - 128

    xs, ys = zip(*pixels)
    return round(sum(map(unwrap, xs)) / len(xs)), round(sum(ys) / len(ys))


game = GameClient()
state = game.observe()
route = json.loads(Path(__file__).with_name("route.json").read_text())
x, y = state["observation"]["center"]
vx = vy = 0
correct_course = False
while not state["done"]:
    view = state["observation"]
    cx, cy = position(view["pixels"], x)
    vx = 0.85 * vx + 0.15 * (cx - x)
    vy = 0.85 * vy + 0.15 * (cy - y)
    x, y = cx, cy
    # At the final turn the current can leave the group short of the edge.
    # Keep the reference path if the group has reached its turning point.
    if state["step"] == 62:
        correct_course = x < 250
    if not correct_course and state["step"] < len(route):
        move = route[state["step"]]
    elif x < 248 and y < 202:
        # Approach the right edge before turning north.
        move = f"{x - 60},{y},60,0"
    else:
        # Account for momentum and keep the group moving north around the wall.
        gx, gy = view["goal"]
        lead = 10
        angle = math.atan2(gy - y - lead * vy, gx + 256 - x - lead * vx)
        dx, dy = round(70 * math.cos(angle)), round(70 * math.sin(angle))
        if x < 273 and dx < 0:
            dx, dy = 0, 70
        move = f"{x % 256 - dx},{y - dy},{dx},{dy}"
    state = game.step(move, state["step"])
