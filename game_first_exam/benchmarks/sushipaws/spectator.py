"""Independent overhead seating chart and scoreboard drawn from public observations."""

from functools import lru_cache
from math import cos, sin, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK, PANEL, WHITE = "#241e39", "#322c49", "#fff6e5"
GOLD, MINT, CORAL, MUTED = "#ffd468", "#82ecd2", "#ff836c", "#c1b6d3"
FUR = ("#ffa353", "#75cecb", "#c29af1", "#f692a5")
CX, CY, SCALE = 239, 238, 38


@lru_cache(maxsize=24)
def font(size):
    return ImageFont.load_default(size=size)


def label(d, x, y, value, size=15, fill=WHITE, anchor="lm", bold=False):
    d.text((x, y), str(value), anchor=anchor, fill=fill, font=font(size), stroke_width=int(bold and size >= 20))


def circle(d, x, y, r, color, outline=None, width=1):
    d.ellipse((x-r, y-r, x+r, y+r), fill=color, outline=outline, width=width)


@lru_cache(maxsize=1)
def table():
    image = Image.new("RGB", (800, 480), INK)
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 477, 479), "#553348")
    for i in range(0, 960, 22):
        d.line((0, i, i, 0), "#663c50", 2)
    d.rectangle((478, 0, 799, 479), INK)
    circle(d, CX, CY+5, 232, "#341f36")
    for r, color in [(232, INK), (228, "#d26348"), (225, "#ffba76"), (221, INK),
                     (218, "#51415c"), (180, INK), (177, "#f68d54"), (173, "#ffe0ab")]:
        circle(d, CX, CY, r, color)
    for i in range(64):
        a = tau * i / 64
        points = [(CX + r*cos(a), CY + r*sin(a)) for r in (182, 216)]
        d.line(points, "#64526d", 2)
    for r in (164, 161, 86, 81):
        circle(d, CX, CY, r, None, "#f3c688", 2)
    for i in range(32):
        a = tau * i / 32
        circle(d, CX + 103*cos(a), CY + 103*sin(a), 2, "#efc489")
    for i in range(4):
        a = tau * (i + 0.5) / 4
        x, y = CX + 130*cos(a), CY + 130*sin(a)
        for j in range(5):
            b = tau * j/5
            circle(d, x+9*cos(b), y+9*sin(b), 6, "#f4c58a")
        circle(d, x, y, 4, "#ffe0ab")
    circle(d, CX, CY, 68, "#f5c286")
    circle(d, CX, CY, 63, "#fff0ca")
    label(d, 501, 29, "SUSHI PAWS", 25, WHITE, bold=True)
    label(d, 502, 88, "STANDINGS", 12, MUTED)
    label(d, 776, 88, "POINTS", 12, MUTED, "rm")
    d.rounded_rectangle((495, 269, 782, 388), 13, PANEL)
    for i, title in enumerate(("EATEN", "BEST", "GOLD", "WASABI")):
        label(d, 532+71*i, 292, title, 12, MUTED, "mm")
    d.line((507, 335, 770, 335), "#554967")
    return image


@lru_cache(maxsize=32)
def face(index, happy, small=False):
    """A different coloured portrait for each seat, shared with the score rows."""
    im = Image.new("RGBA", (58, 58))
    d = ImageDraw.Draw(im)
    fur = FUR[index]
    for s in (-1, 1):
        ear = [(29+s*22, 28), (29+s*19, 6), (29+s*4, 16)]
        d.polygon(ear, fur, INK, width=3)
        d.polygon([(29+s*17, 20), (29+s*16, 12), (29+s*10, 16)], "#f67b78")
    d.rounded_rectangle((7, 14, 51, 49), 16, fur, INK, width=3)
    d.ellipse((15, 31, 43, 46), "#fff0d9")
    for x in (25, 33):
        d.line((x, 16, x, 20), INK, 2)
    for s in (-1, 1):
        x = 29+s*10
        if happy:
            d.line([(x-3, 29), (x, 26), (x+3, 29)], INK, 2)
        else:
            d.ellipse((x-2, 24, x+2, 31), INK)
            circle(d, x, 26, 1, WHITE)
        d.line((x+s*2, 34, x+s*6, 34), "#ef7170", 2)
        for j in (-1, 1):
            d.line((29+s*18, 35+j*2, 29+s*26, 35+j*4), INK, 2)
        d.arc((25+s*4, 32, 33+s*4, 39), 0, 180, INK, 2)
    d.polygon([(26, 31), (32, 31), (29, 34)], INK)
    if index == 0:
        d.polygon([(23, 45), (35, 45), (29, 53)], CORAL, INK, 2)
    n = 33 if small else 44
    return im.resize((n, n), Image.Resampling.LANCZOS)


@lru_cache(maxsize=16)
def plate(kind):
    im = Image.new("RGBA", (46, 46))
    d = ImageDraw.Draw(im)
    x = y = 23
    if not kind:
        circle(d, x, y, 10, "#443951", "#87738d")
        return im
    rim = GOLD if kind == "Golden" else CORAL if kind == "Wasabi" else "#e3dfdf"
    circle(d, x, y+2, 18, INK)
    circle(d, x, y, 18, rim, INK, 2)
    circle(d, x, y, 14, WHITE, "#cfc6bf")
    if kind in ("Maki", "Ikura", "Avocado"):
        circle(d, x, y, 11, "#204345", INK)
        circle(d, x, y, 8, WHITE if kind == "Maki" else "#527f44")
        if kind == "Ikura":
            for a, b in [(-4, -4), (4, -4), (-4, 4), (4, 4), (0, 0)]:
                circle(d, x+a, y+b, 3, "#ff633d", "#c83f32")
                circle(d, x+a-1, y+b-1, 1, GOLD)
        elif kind == "Maki":
            circle(d, x, y, 4, CORAL)
        else:
            d.pieslice((15, 15, 31, 31), 30, 270, "#bbdc71")
    elif kind == "Wasabi":
        d.polygon([(10, 30), (23, 10), (36, 30)], "#8ac736", INK, 2)
        d.line((x, y-5, x, y+1), INK, 2)
        circle(d, x, y+4, 1, INK)
    elif kind == "Catnip":
        d.ellipse((13, 12, 23, 26), "#41a68c", INK)
        d.ellipse((22, 16, 34, 29), "#77c975", INK)
        d.line((22, 22, 24, 34), "#297156", 3)
    elif kind == "Golden":
        pts = [(x+sin(i*tau/10)*(14 if i%2 == 0 else 7),
                y-cos(i*tau/10)*(14 if i%2 == 0 else 7)) for i in range(10)]
        d.polygon(pts, GOLD, "#ba660d", 2)
    else:
        topping = {"Tuna": "#d92e51", "Tamago": "#ffbb32", "Shrimp": "#ff9679"}.get(kind, "#fb6940")
        d.rounded_rectangle((10, 17, 36, 32), 7, WHITE, INK)
        d.rounded_rectangle((10, 14, 36, 27), 5, topping, INK)
        if kind == "Tamago":
            d.rectangle((20, 14, 26, 31), "#244746")
        elif kind != "Tuna":
            for a in (14, 21, 28):
                d.line((a, 25, a+4, 16), WHITE, 2)
            if kind == "Shrimp":
                d.polygon([(33, 22), (39, 16), (39, 29)], CORAL, INK)
    return im


def place(image, icon, x, y):
    image.paste(icon, (round(x)-icon.width//2, round(y)-icon.height//2), icon)


def draw(state, family, steps, limit):
    image = table().copy()
    d = ImageDraw.Draw(image)
    target = state["target"]
    chain = state["chain"]
    if chain:
        d.arc((CX-66, CY-66, CX+66, CY+66), -90, -90+90*state["left"], "#d9663c", 6)
    label(d, CX, CY-29, "LUCKY" if state["lucky"] > 0 else "MISO", 14, "#965138", "mm")
    label(d, CX, CY, chain, 30, INK, "mm", True)
    label(d, CX, CY+27, "CHAIN", 13, "#965138", "mm")
    for x, z, kind, _ in state["plates"]:
        place(image, plate(kind), CX+x*SCALE, CY+z*SCALE)
    cats = state["cats"]
    for i in (3, 2, 1, 0):
        cat = cats[i]
        x, y = CX+cat["x"]*SCALE, CY+cat["z"]*SCALE
        a = cat["facing"]
        if i == 0:
            circle(d, x, y, 22, None, INK, 3)
            circle(d, x, y, 21, None, GOLD, 3)
        dx, dy = sin(a), cos(a)
        d.polygon([(x+28*dx, y+28*dy), (x+19*dx+5*dy, y+19*dy-5*dx),
                   (x+19*dx-5*dy, y+19*dy+5*dx)], FUR[i], INK)
        place(image, face(i, cat["busy"] > 0), x, y)
    status = state["status"]
    flag = MINT if status == "WIN" else CORAL if status == "LOSS" else GOLD
    d.rounded_rectangle((708, 14, 781, 44), 14, flag)
    label(d, 744, 29, status, 15, INK, "mm")
    remaining = max(0, 75-state["ticks"]/60)
    label(d, 502, 60, family.upper(), 14, GOLD)
    label(d, 779, 60, f"{remaining:.1f}s   |   {steps} / {limit}", 15, WHITE, "rm")
    high = max(1, *(c["score"] for c in cats))
    for j, i in enumerate(sorted(range(4), key=lambda i: -cats[i]["score"])):
        cat = cats[i]
        y = 117+j*40
        if i == 0:
            d.rounded_rectangle((494, y-18, 782, y+19), 9, "#523648")
        label(d, 507, y, j+1, 13, FUR[i])
        place(image, face(i, cat["busy"] > 0, True), 541, y)
        label(d, 566, y-4, cat["name"], 16, FUR[i])
        effect = next((name for name in ("wasabi", "stunned", "busy", "catnip") if cat[name] > 0), "")
        label(d, 649, y-4, effect, 13, MUTED)
        label(d, 773, y-4, f'{cat["score"]:,}', 17, WHITE, "rm")
        d.line((566, y+10, 773, y+10), "#544664", 3)
        if cat["score"]:
            d.line((566, y+10, 566+round(207*cat["score"]/high), y+10), FUR[i], 3)
    for i, key in enumerate(("eaten", "best", "golden", "wasabiHits")):
        need = target.get(key, 0)
        value = state[key]
        shown = f"{value}/{need}" if need else str(value)
        fill = CORAL if i == 3 and value else MINT if need and value >= need else WHITE
        label(d, 532+71*i, 315, shown, 17, fill, "mm")
    label(d, 510, 361, "LAST BITE", 12, MUTED)
    bite = state["bite"]
    if bite:
        place(image, plate(bite[1]), 618, 361)
    label(d, 651, 361, bite[1] if bite else "Waiting", 17)
    label(d, 502, 412, f'MISO   /   RANK {state["rank"]}', 16, GOLD)
    label(d, 778, 412, f'{state["score"]:,} pts', 19, WHITE, "rm")
    share = state["score"] / max(1, sum(c["score"] for c in cats))
    label(d, 502, 447, f'Share {share:.1%}    /    Round {100*state["round_score"]:.2f}', 15, MINT)
    return np.array(image)
