"""Keep the leading particle in the channel before turning toward the exit."""
import json
import math
from pathlib import Path

from game_client import GameClient


def steer(view, step):
    goal = view["goal"]
    x, y = min(view["pixels"], key=lambda point: math.dist(point, goal))
    # Avoid the left wall until the stream can turn past the bottom corner.
    tx, ty = (40, 34) if step < 110 and x > 30 else goal
    angle = math.atan2(ty - y, tx - x)
    dx, dy = round(70 * math.cos(angle)), round(70 * math.sin(angle))
    return f"{x - dx},{y - dy},{dx},{dy}"


game = GameClient()
state = game.observe()
route = json.loads(Path(__file__).with_name("route.json").read_text())
lagging = False
while not state["done"]:
    step = state["step"]
    view = state["observation"]
    if step == 82:
        # The planned turn assumes that the front has already crossed y=112.
        lagging = min(y for x, y in view["pixels"]) > 112
    move = steer(view, step) if lagging or step >= len(route) else route[step]
    state = game.step(move, expected_step=step)
