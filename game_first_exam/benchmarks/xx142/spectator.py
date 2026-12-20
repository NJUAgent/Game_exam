"""Top-down replay from live map coordinates, switch state and overlapping loop clocks."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG, PANEL, FLOOR, GRID = "#071322", "#10243b", "#123451", "#16314b"
INK, MUTED, WALL = "#f5fbff", "#95b4cf", "#87aac5"
PLAYER, SWITCH, SHUT, EXIT = "#4ef5ed", "#f6bf54", "#ff656f", "#8dec92"
GHOSTS = ("#ba96ff", "#ff92c4", "#87b0ff", "#ffb78d")


@lru_cache(maxsize=8)
def font(size):
    return ImageFont.load_default(size=size)


@lru_cache(maxsize=8)
def backdrop(walls, start):
    background = Image.new("RGB", (896, 576), BG)
    draw = ImageDraw.Draw(background)
    x, y = zip(*(p for chain in walls for p in chain))
    scale = min(528 / (max(x) - min(x)), 438 / (max(y) - min(y)))

    def project(point):
        return (round(307 + (point[0] - (min(x) + max(x)) / 2) * scale),
                round(316 + (point[1] - (min(y) + max(y)) / 2) * scale))

    for chain in walls:
        draw.line([project(p) for p in chain], fill=WALL, width=3, joint="curve")
    ImageDraw.floodfill(background, project(start), tuple(bytes.fromhex(FLOOR[1:])))
    for u in range(34, 584, 22):
        for v in range(94, 548, 22):
            if background.getpixel((u, v)) == (7, 19, 34):
                draw.point((u, v), fill=GRID)
    draw.rounded_rectangle((603, 77, 873, 552), radius=14, fill=PANEL)
    draw.line((24, 60, 872, 60), fill=GRID, width=2)
    return background, project, scale


def draw(state, family, steps, limit):
    walls = tuple(tuple(map(tuple, chain)) for chain in state["walls"])
    background, project, scale = backdrop(walls, tuple(state["start"]))
    image = background.copy()
    d = ImageDraw.Draw(image)
    tick = state["tick"]
    win = state["status"] == "WIN"
    status = "CLEARED" if win else "LIMIT" if steps == limit else "PLAY"

    def label(x, y, text, color=INK, size=16, anchor="lm"):
        d.text((x, y), text, fill=color, font=font(size), anchor=anchor)

    def ring(pos, r, outline, fill=None, width=2):
        x, y = project(pos)
        d.ellipse((x-r, y-r, x+r, y+r), outline=outline, fill=fill, width=width)

    label(25, 30, "xx142-b2.exe", INK, 25)
    label(203, 30, family.upper(), PLAYER, 18)
    label(415, 30, f"LEVEL   {state['level']}", INK, 17)
    label(603, 30, f"STEP   {steps} / {limit}", MUTED, 16)
    label(871, 30, status, SHUT if status == "LIMIT" else EXIT, 18, "rm")
    for door in state["doors"]:
        a, b = map(project, door["line"])
        if door["open"]:
            for x, y in (a, b):
                d.ellipse((x-3, y-3, x+3, y+3), fill=EXIT)
        else:
            d.line((a, b), fill=SHUT, width=5)
    ring(state["start"], max(8, round(14 * scale)), MUTED)
    ring(state["exit"], max(10, round(20 * scale)), EXIT, width=3)
    ring(state["exit"], 4, EXIT, EXIT)
    for switch in state["switches"]:
        r = max(7, round(15 * scale))
        ring(switch["at"], r, SWITCH, SWITCH if switch["pressed"] else BG)
        if not switch["pressed"]:
            ring(switch["at"], 2, SWITCH, SWITCH, 1)
    for ghost, color in zip(state["ghosts"], GHOSTS):
        if ghost["active"]:
            ring(ghost["at"], max(5, round(10 * scale)), color, color)
    ring(state["player"], max(6, round(10 * scale)), INK, PLAYER)

    label(625, 106, f"LOOP   {state['attempt']}", MUTED, 15)
    label(851, 106, f"{state['cleared']} / {state['total']}   cleared", EXIT, 15, "rm")
    label(625, 147, f"{(260-tick)/20:.2f} s", PLAYER, 30)
    label(851, 149, f"{tick} / 260", MUTED, 14, "rm")
    d.rounded_rectangle((625, 174, 851, 181), radius=3, fill=BG)
    d.rounded_rectangle((625, 174, 625 + round(226 * tick / 260), 181), radius=3, fill=PLAYER)
    label(625, 211, "RECORDED LOOPS", MUTED, 14)
    for i, color in enumerate(GHOSTS):
        top = 240 + i * 34
        if i < len(state["ghosts"]):
            ghost = state["ghosts"][i]
            color = color if ghost["active"] else MUTED
            label(625, top, f"#{i+1}", color, 15)
            end = 663 + round(136 * ghost["ticks"] / 260)
            d.line((663, top, end, top), fill=color, width=3)
            label(851, top, str(ghost["ticks"]), color, 15, "rm")
        else:
            d.line((663, top, 799, top), fill=GRID, width=2)
    x = 663 + round(136 * tick / 260)
    d.line((x, 228, x, 354), fill=INK)
    d.line((625, 373, 851, 373), fill=GRID, width=2)
    for i, (color, text) in enumerate(((PLAYER, "Player"), (SWITCH, "Switch"),
                                        (SHUT, "Closed door"), (EXIT, "Exit"))):
        y = 404 + 38*i
        if color == SHUT:
            d.line((626, y, 642, y), fill=color, width=4)
        else:
            d.ellipse((627, y-7, 641, y+7), fill=color if color == PLAYER else None, outline=color, width=2)
        label(659, y, text, INK, 16)
    return np.asarray(image)
