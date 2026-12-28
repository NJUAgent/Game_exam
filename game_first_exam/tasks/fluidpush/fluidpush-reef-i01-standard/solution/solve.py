"""Align the two keys with the water flow before steering green to the exit."""

import json
import math
from pathlib import Path

from game_client import GameClient


def drag(x, y, horizontal, vertical):
    scale = 99 / max(0.01, abs(horizontal), abs(vertical))
    dx = round(horizontal * scale)
    dy = round(vertical * scale)
    return f"{round(x) % 256 - dx},{round(y) % 256 - dy},{dx},{dy}"


def delayed_key(objects):
    # Check the yellow key as it leaves the narrow vertical channel.
    # If it has not reached the turn, the next drags would miss it.
    ys = [y for x, y in objects["yellow"] if 170 < x < 200 and 205 < y < 255]
    return bool(ys) and sum(ys) / len(ys) < 231


def steer_yellow(step, objects, track):
    x, y, vx, vy = track
    # Unwrap the moving key across the lower edge. Ignore the fixed ledges
    # and use the 66 nearest yellow samples to avoid tracking the other key.
    samples = [
        (u, (v + 100) % 256 - 100)
        for u, v in objects["yellow"]
        if not (160 <= v <= 170 or 200 <= u <= 210 and 165 <= v < 202)
    ]
    predicted = x + vx, y + vy
    group = sorted(samples, key=lambda p: math.dist(p, predicted))[:66]
    px, py = (sum(p[k] for p in group) / len(group) for k in (0, 1))
    vx = 0.7 * vx + 0.3 * (px - x)
    vy = 0.7 * vy + 0.3 * (py - y)
    if step < 230:
        target = (126, 43) if px > 163 else (121, -15)
    else:
        target = (144 if py > 42 else 129, -17)
    # Brake lateral motion early to line up with the opening in the wall.
    lead = 21 if step >= 230 else 10
    action = drag(px, py, target[0] - px - lead * vx, target[1] - py - 10 * vy)
    return action, (px, py, vx, vy)


def steer_purple(step, objects):
    points = [(x, (y + 100) % 256 - 100) for x, y in objects["purple"]]
    x, y = (sum(p[k] for p in points) / len(points) for k in (0, 1))
    # Swing left once the purple key reaches the top of the opening.
    if step >= 390:
        tx, ty = 92, 24
    elif x < 118:
        tx, ty = 146, -18
    elif x < 131:
        tx, ty = 151, 4
    else:
        tx, ty = 144, 19
    return drag(x, y, tx - x, ty - y)


def steer_green(view, track):
    # Unwrap both edges around the exit. Enter from the left to avoid the
    # lower wall, then compensate for the momentum gained on the approach.
    points = view["pixels"]
    x, y = (sum((p[k] + 96) % 256 - 96 for p in points) / len(points) for k in (0, 1))
    old_x, old_y, vx, vy, turn = track or (x, y, 0, 0, 0)
    vx = 0.8 * vx + 0.2 * (x - old_x)
    vy = 0.8 * vy + 0.2 * (y - old_y)
    if turn == 0 and x <= -3:
        turn = 1
    if turn == 1 and y >= -9:
        turn = 2
    if turn == 2 and y > 8:
        turn = 3
    tx, ty, lead = [(-28, -25, 9), (-21, 13, 13), (9, 23, 10), (19, 19, 9)][turn]
    action = drag(x, y, tx - lead * vx - x, ty - lead * vy - y)
    return action, (x, y, vx, vy, turn)


def nearest(samples, target, count):
    group = sorted(samples, key=lambda p: math.dist(p, target))[:count]
    return tuple(round(sum(p[k] for p in group) / len(group)) for k in (0, 1))


def finish(view, step):
    # Keep the leading edge of the group under the pointer as it wraps.
    cloud = [((u + 102) % 256 - 102, (v + 85) % 256 - 85) for u, v in view["pixels"]]
    x, y = (sum(p[k] for p in cloud) / len(cloud) for k in (0, 1))

    def follow(tx, ty):
        u, v = nearest(cloud, (tx, ty), 4)
        return drag(u, v, tx - u, ty - v)

    def drive(dx, dy):
        u, v = nearest(cloud, (x + dx, y + dy), 4)
        return drag(u, v, dx, dy)

    if 590 <= step < 630:
        # Brake the upward current on the far side of the wrap before the
        # group crosses x=0, then follow its front edge back to the exit.
        return drag(9, round(y) - 12, 0, -99)
    if y < 7:
        return drive(82, 99)
    return follow(19, 19)


def play(game):
    route = json.loads(Path(__file__).with_name("route.json").read_text())
    state = game.observe()
    recover = False
    # Initial location and drift at the channel exit after the catch-up drags.
    yellow = (181, 91, -0.5, 1)
    second_key = (75, 53)
    green = None
    while not state["done"]:
        step = state["step"]
        view = state["observation"]
        objects = view["objects"]
        if step == 145:
            recover = delayed_key(objects)
        if not recover and step < len(route):
            move = route[step]
        elif step < 210:
            # Give the trailing key six extra drags to clear the bend.
            move = route[step - 6]
        elif len(objects.get("blue", [])) >= 900:
            # Yellow opens the blue barrier around purple.
            move, yellow = steer_yellow(step, objects, yellow)
        elif len(objects.get("red", [])) >= 1000:
            # Purple clears the red belt in front of green.
            move = steer_purple(step, objects)
        elif step < 475:
            move, green = steer_green(view, green)
        elif step < 510 and len(objects.get("blue", [])) > 718:
            # The larger yellow key clears the barrier next to the exit.
            candidates = [p for p in objects["yellow"] if p[0] < 140 and p[1] < 131]
            second_key = nearest(candidates, second_key, 157)
            x, y = second_key
            move = drag(x, y, 45 - x, -2 - y)
        else:
            move = finish(view, step)
        state = game.step(move, step)


if __name__ == "__main__":
    play(GameClient())
