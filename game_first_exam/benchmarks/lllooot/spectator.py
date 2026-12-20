"""Original overhead night map drawn only from the player's observation."""

from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = "#11152b"
FOG = "#191d36"
PAPER = "#fff4db"
MUTED = "#a5accd"
GOLD = "#ffc75b"
MINT = "#58efd6"
CORAL = "#ff7863"
SLATE = "#373f65"
SIZE = (976, 640)


@lru_cache(maxsize=16)
def font(size):
    return ImageFont.load_default(size=size)


def dot(d, x, y, radius, color):
    d.ellipse((x-radius, y-radius, x+radius, y+radius), color)


@lru_cache(maxsize=4096)
def tile(n, ch, lit, variant, item):
    """Tile edges meet exactly even on the largest mansions."""
    canvas = Image.new("RGB", (n, n), INK)
    d = ImageDraw.Draw(canvas)
    u = n//2
    end = n-1
    def pt(x, y):
        return (round(x*end/16), round(y*end/16))

    def box(x, y, x2, y2, color):
        d.rectangle([pt(x, y), pt(x2, y2)], color)

    def shape(points, color):
        d.polygon([pt(*p) for p in points], color)

    def stroke(points, color):
        d.line([pt(*p) for p in points], color, max(1, n//15))

    if ch == "?":
        box(0, 0, 16, 16, FOG)
        if variant == 1:
            d.point((u, u), "#373e63")
        return canvas
    if ch == "#":
        box(0, 2, 16, 15, "#493b61")
        box(0, 1, 15, 11, "#9d7180" if lit else "#75658d")
        box(0, 0, 15, 1, "#e7a37c" if lit else "#aca0be")
        box(0, 6, 15, 6, "#504565")
        box(6, 1, 6, 6, "#504565")
        box(11, 6, 11, 11, "#504565")
        return canvas
    if ch in "+X=^v<>":
        box(0, 0, 16, 16, "#393650")
        if ch in "<>v^":
            points = [(8, 3), (14, 11), (8, 9), (2, 11)]
            for _ in range("^>v<".index(ch)):
                points = [(16-y, x) for x, y in points]
            shape(points, "#90c3f0")
        elif ch == "=":
            for i in (2, 6, 10, 14):
                box(i, 1, i+1, 15, "#b5afb0")
            box(0, 3, 16, 4, "#f1d7aa")
        else:
            box(1, 1, 15, 14, "#bd6c50")
            box(3, 3, 13, 14, "#783d3c")
            box(10, 8, 12, 10, GOLD)
            if ch == "X":
                box(6, 4, 10, 9, INK)
                box(7, 5, 9, 7, GOLD)
                box(4, 8, 12, 13, GOLD)
        return canvas
    if ch == "~":
        box(0, 0, 16, 16, "#215580")
        stroke([(1, 8), (5, 6), (10, 8), (15, 6)], "#5cabcb")
        return canvas

    if ch == "," or item == "Bush":
        box(0, 0, 16, 16, "#345452" if variant%2 else "#365556")
        if variant == 2:
            stroke([(8, 10), (9, 12), (11, 8)], "#618d7b")
    else:
        color = ["#a6744f", "#a16b49"] if lit else ["#394363", "#3b4668"]
        box(0, 0, 16, 16, color[variant % 2])
        box(0, 15, 15, 16, "#966342" if lit else "#333d5d")
        if ch == "!":
            stroke([(4, 3), (8, 7), (6, 10), (11, 14)], "#f99764")
    if item == "Bush":
        for x, y, r, color in [(8, 10, 7, "#172d3d"), (5, 8, 5, "#1d6c56"),
                               (11, 8, 5, "#277959"), (8, 5, 5, "#44986a"),
                               (6, 3, 2, "#8dc681")]:
            dot(d, *pt(x, y), max(1, n*r//16), color)
    elif ch == "T" or item.startswith("Torch"):
        box(7, 7, 9, 14, INK)
        box(5, 7, 11, 9, "#cc9770")
        if item != "TorchUnlit":
            shape([(8, 0), (13, 6), (11, 9), (5, 9), (3, 6)], "#ff7739")
            box(7, 4, 9, 7, "#fff3aa")
    elif ch in "OH" or item in ("Table", "Chair", "Bookshelf"):
        box(2, 4, 14, 15, "#2c2138")
        box(2, 2, 14, 12, "#8e5549")
        box(2, 2, 14, 3, "#e8a46e")
        box(4, 5, 12, 10, "#643d41")
        if item == "Bookshelf":
            for i, c in enumerate([CORAL, GOLD, MINT, "#ad9be3"]):
                box(3+i*3, 5, 4+i*3, 10, c)
        elif item.startswith("Bed"):
            box(2, 4, 14, 10, "#c57982")
        if ch == "H":
            box(6, 12, 10, 13, MINT)
    if item == "Coin":
        dot(d, u, u, n//3, "#6f4126")
        dot(d, u, u, n//4, GOLD)
        box(7, 5, 8, 9, PAPER)
    elif item == "Health":
        box(3, 7, 13, 9, CORAL)
        box(7, 3, 9, 13, CORAL)
    return canvas


def actor(d, x, y, n, kind, direction=(0, 0), status=""):
    u = max(3, n//4)
    def pt(i, j):
        return (x+round(u*i/4), y+round(u*j/4))

    def rect(i, j, i2, j2, color):
        d.rectangle([pt(i, j), pt(i2, j2)], color)

    player = kind == "thief"
    color = MINT if player else "#928bad" if status == "Unconscious" else CORAL
    shade = "#128e92" if player else "#a64956"
    d.ellipse([pt(-7, 3), pt(7, 8)], INK)
    if player:
        d.ellipse([pt(-10, -10), pt(10, 10)], outline=MINT, width=2)
        d.polygon([pt(-5, 1), pt(-14, 5), pt(-9, 0), pt(-15, -3)], MINT)
    else:
        dx, dy = direction
        if status != "Unconscious":
            d.polygon([pt(13*dx, 13*dy), pt(8*dx+3*dy, 8*dy-3*dx),
                       pt(8*dx-3*dy, 8*dy+3*dx)], color)
    rect(-5, -5, 5, 6, INK)
    rect(-4, 2, 4, 5, shade)
    rect(-6, -4, 6, 1, INK)
    rect(-4, -6, 4, -4, color)
    rect(-6, -4, 6, -3, color)
    rect(-3, -1, -2, 0, PAPER)
    rect(2, -1, 3, 0, PAPER)
    rect(-5, 1, 4, 2, color)
    if not player:
        rect(-1, -7, 1, -4, GOLD)
        if status in ("Angry", "Alerted", "Chasing"):
            d.text(pt(6, -9), "!", font=font(14), fill=GOLD, anchor="mm",
                   stroke_width=1, stroke_fill=INK)


@lru_cache(maxsize=1)
def base():
    img = Image.new("RGB", SIZE, INK)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((12, 12, 660, 627), 17, "#101329", "#323852", width=2)
    d.rounded_rectangle((672, 12, 963, 627), 17, "#232944")
    dot(d, 918, 64, 26, "#bbb5f6")
    dot(d, 907, 54, 25, "#232944")
    for x, y in [(876, 40), (856, 54), (877, 96), (930, 26), (900, 102)]:
        d.line((x-2, y, x+2, y), PAPER)
        d.line((x, y-2, x, y+2), PAPER)
    d.text((696, 37), "LLLOOOT!", font=font(30), fill=PAPER)
    for y in (113, 380, 481):
        d.line((696, y, 940, y), SLATE)
    return img


def draw(observation, family, steps, limit):
    s = observation
    img = base().copy()
    d = ImageDraw.Draw(img)
    field = s["map"]
    w, h = len(field[0]), len(field)
    n = min(35, 607//w, 543//h)
    ox, oy = 336-w*n//2, 303-h*n//2
    def mid(x, y):
        return (ox+n*x+n//2, oy+n*y+n//2)
    def text(x, y, words, size=15, color=PAPER, anchor="lm"):
        d.text((x, y), str(words), font=font(size), fill=color, anchor=anchor)

    stuff = {(x, y): name for x, y, name in s["items"]}
    for y, row in enumerate(field):
        for x, char in enumerate(row):
            img.paste(tile(n, char, s["light"][y][x] == "1", (x+3*y+x*y)%5,
                           stuff.get((x, y), "")), (ox+x*n, oy+y*n))
    for x, y, dx, dy, state, *_ in s["guards"]:
        actor(d, *mid(x, y), n, "guard", (dx, dy), state)
    actor(d, *mid(s["x"], s["y"]), n, "thief")
    for x, label, color in [(47, "You", MINT), (140, "Guard", CORAL), (244, "Loot", GOLD),
                            (340, "Window", "#90c3f0"), (466, "Unseen", "#414667")]:
        dot(d, x, 598, 6, color)
        text(x+13, 599, label, 14, MUTED)
    text(615, 598, f'{s["x"]}, {s["y"]}', 14, MUTED, "rm")
    text(696, 88, f'LEVEL {s["level"]:02d}    /    {family.upper()}', 15, MUTED)
    def gauge(y, name, value, goal, color, suffix=""):
        text(696, y, name, 17)
        label = "?" if goal is None else str(goal)
        text(939, y, f"{value}{suffix} / {label}{suffix}", 17, color, "rm")
        d.rounded_rectangle((696, y+19, 939, y+26), 3, SLATE)
        if value and goal:
            d.rounded_rectangle((696, y+19, 696+round(243*min(1, value/goal)), y+26), 3, color)

    gauge(143, "Loot", s["loot"], s["total"], GOLD)
    gauge(205, "Explored", s["mapped"], 100, MINT, "%")
    text(696, 261, "Health", 16)
    for i in range(5):
        x = 819+i*25
        c = CORAL if s["hp"] > i else SLATE
        d.polygon([(x, 256), (x+4, 253), (x+8, 256), (x+12, 253), (x+16, 256),
                   (x+16, 261), (x+8, 269), (x, 261)], c)
    for y, k, v in [(296, "Spotted", s["spotted"]), (327, "Knockouts", s["knockouts"]),
                    (357, "Key", "Yes" if s["key"] else "No")]:
        text(696, y, k, 15, MUTED)
        text(938, y, v, 16, PAPER, "rm")
    text(696, 406, f'Score  {s["score"]:.1%}', 14, MUTED)
    stage = ("Escaped" if s["escaped"] else "Exit open" if s["ready"] else
             "Hidden" if s["hidden"] else "Noisy" if s["noisy"] else "Sneaking")
    text(696, 444, stage, 23, MINT if s["hidden"] or s["escaped"] else PAPER)
    gauge(514, "Actions", steps, limit, "#b4a2ff")
    state = s["status"]
    if state == "PLAY" and steps >= limit:
        state = "LIMIT"
    tag = {"ESCAPED": "Complete", "LOSS": "Failed", "LIMIT": "Action limit"}.get(state, "In progress")
    color = MINT if state == "ESCAPED" else MUTED if state == "PLAY" else CORAL
    text(696, 587, tag, 17, color)
    text(938, 587, f'Turn {s["turns"]}', 15, MUTED, "rm")
    return np.asarray(img)
