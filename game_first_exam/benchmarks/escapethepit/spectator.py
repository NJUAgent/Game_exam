"""Audit view of native cells, snake order, and transfers between floors."""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = "#0c1826"
PANEL = "#16293d"
TEXT = "#edf7fb"
MUTED = "#9bb5ce"
GOLD = "#ffce65"
GREEN = "#55e6bf"
RED = "#ff7d79"
BLUE = "#69b8ff"


@lru_cache
def font(size):
    return ImageFont.load_default(size=size)


def draw(state, last_exit, key, tick, limit):
    image = Image.new("RGB", (896, 576), INK)
    canvas = ImageDraw.Draw(image)
    # Exit events show the crossing before the browser moves the player back
    # to the start of the next floor. The side panel shows the resulting depth.
    board = last_exit or state
    player = state["exit"] if last_exit else state["player"]
    target, depth = state["target_depth"], state["depth"]

    def text(x, y, label, size=16, color=TEXT, anchor="lm"):
        canvas.text((x, y), label, color, font=font(size), anchor=anchor)

    def center(pos):
        x, y = pos
        return 49 + x * 54, 85 + y * 54

    text(22, 29, "ESCAPE THE PIT", 24)
    text(505, 29, f"FLOOR   {board['depth']}", 17, MUTED, "rm")
    for y in range(9):
        for x in range(9):
            a, b = center((x, y))
            fill = "#1a3046" if (x + y) % 2 else PANEL
            canvas.rounded_rectangle((a-26, b-26, a+26, b+26), 5, fill)
    a, b = center(state["exit"])
    canvas.rounded_rectangle((a-23, b-23, a+23, b+23), 7, "#2b514c", GREEN, 3)
    canvas.line([(a-9, b), (a+10, b)], GREEN, 4)
    canvas.line([(a+1, b-10), (a+11, b), (a+1, b+10)], GREEN, 4)

    for name, color in (("red", RED), ("blue", BLUE)):
        cells = board[name]
        if not cells:
            continue
        canvas.line([center(cell) for cell in cells], color, 17)
        for i in reversed(range(len(cells))):
            a, b = center(cells[i])
            radius = 19 if i == 0 else 15 - i
            canvas.rounded_rectangle((a-radius, b-radius, a+radius, b+radius), 9, color)
            if i == 0:
                text(a, b, name[0].upper(), 19, INK, "mm")
    a, b = center(player)
    canvas.ellipse((a-18, b-18, a+18, b+18), GOLD)
    text(a, b, "P", 19, INK, "mm")

    canvas.rounded_rectangle((534, 23, 873, 545), 19, PANEL)
    text(560, 61, "DEPTH", 15, MUTED)
    text(560, 107, str(depth), 51)
    text(627, 112, f"Target   {target}", 22, GREEN)
    for i in range(9 - target):
        x = 560 + i * 32
        canvas.rounded_rectangle((x, 155, x+26, 163), 3, GREEN if i < 9 - depth else "#37506a")
    text(560, 207, f"Action   {tick} / {limit}", 20)
    text(844, 207, key.upper() if key else "START", 18, GOLD, "rm")

    if state["status"] == "WIN":
        label, color = ("Escaped!" if state["escaped"] else "Target reached"), GREEN
    elif tick == limit:
        label, color = "Out of moves", RED
    elif state["event"] == "caught":
        label, color = "Caught! One floor back", RED
    elif last_exit:
        label, color = "Floor clear", GREEN
    else:
        label, color = "In play", TEXT
    text(560, 269, label, 23, color)
    canvas.line((560, 313, 844, 313), "#39516a", 1)
    for i, (code, label, color) in enumerate([
        ("P", "Player", GOLD), ("R", "First pursuer", RED),
        ("B", "Second pursuer", BLUE), (">", "Exit", GREEN),
    ]):
        y = 355 + i * 48
        canvas.rounded_rectangle((560, y-14, 588, y+14), 8, color)
        text(574, y, code, 16, INK, "mm")
        text(604, y, label, 17)
    return np.asarray(image)
