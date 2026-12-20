"""Independent atlas of the player's map and current town-panel counters."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from metric_rules import progress

INK, CREAM, GOLD, MINT = "#163345", "#fff3d7", "#ffc75a", "#7adccd"
W, H, SIDE = 1024, 640, 688
NAMES = {"settlers": "Island 42", "village": "Island 68"}
NOUNS = {"food": "Fed homes", "bread": "Homes with bread", "cloth": "Homes with cloth",
         "faith": "Homes with faith", "orders": "Crown deliveries", "rank": "Village rank"}
SIGNS = {"townhall": "H", "fishery": "F", "smokehouse": "S", "lumberjack": "L", "sawmill": "P",
         "quarry": "Q", "farm": "W", "mill": "M", "bakery": "B", "sheep": "Y", "weaver": "C",
         "chapel": "+", "market": "$"}


@lru_cache(maxsize=16)
def font(size):
    return ImageFont.load_default(size=size)


def text(d, x, y, value, size=16, color=CREAM, anchor="lm"):
    d.text((x, y), str(value), fill=color, font=font(size), anchor=anchor)


def map_view(d, state):
    rows = state["rows"]
    x0, y0 = state["origin"]
    n = 16
    # Island relief and a two-tone coastal shelf around the charter.
    tiles = [(24 + n*i, 72 + n*j, symbol)
             for j, row in enumerate(rows) for i, symbol in enumerate(row) if symbol != " "]
    for y in range(68, 576, 16):
        for x in range((y % 3)*8, SIDE - 10, 32):
            d.line((x, y, x+6, y), "#387688")
    for radius, offset, color in ((7, 4, "#4e909b"), (3, 4, "#87c8bc"), (0, 4, "#ac8963")):
        for x, y, _ in tiles:
            d.rectangle((x-radius, y+offset-radius, x+n-1+radius, y+offset+n-1+radius), color)
    for x, y, symbol in tiles:
        base = ("#d4db99", "#d1d994", "#dae09e", "#d4db99")[(x//n*3 + y//n*7 + (x*y//256)) % 4]
        color = {"=": "#909894", "#": "#e9be84", "+": "#7ab667", "~": "#468fa2",
                 "%": "#dcac4c"}.get(symbol, base)
        d.rectangle((x, y, x+15, y+15), color)
        if symbol in "=#":
            d.rectangle((x+2, y+2, x+13, y+13), "#fff0c0" if symbol == "#" else "#d4dacc")
        elif symbol == "%":
            for a in (1, 6, 11):
                d.line((x+a, y+2, x+a, y+13), "#ffe18b", 2)
        elif symbol == "~":
            d.line((x+5, y+8, x+10, y+8), "#9adddd", 2)
        elif symbol == "*":
            d.rectangle((x+7, y+9, x+8, y+14), "#725343")
            d.polygon([(x+1,y+12), (x+7,y), (x+14,y+12)], "#387257")
            d.polygon([(x+2,y+10), (x+7,y), (x+7,y+10)], "#609450")
        elif symbol in "SO":
            d.polygon([(x+2,y+12), (x+5,y+4), (x+10,y+2), (x+14,y+12)],
                      "#aa6348" if symbol == "O" else "#879495", INK)
            d.line((x+6,y+6,x+10,y+4), CREAM, 2)
        elif symbol == "+":
            d.ellipse((x+5, y+5, x+9, y+9), GOLD)
        elif symbol in "hx123":
            roof = {"1": "#cc553f", "2": "#426ccc", "3": "#783b88"}.get(symbol, "#9f9d84")
            d.rectangle((x+2, y+5, x+13, y+14), CREAM, INK)
            d.polygon([(x+1, y+7), (x+7, y+1), (x+14, y+7)], roof, INK)
            d.rectangle((x+7, y+10, x+9, y+14), INK)
        elif symbol == "!":
            d.line((x+3, y+3, x+12, y+12), "#b52f33", 3)
            d.line((x+3, y+12, x+12, y+3), "#b52f33", 3)
    for kind, x, y, size, mode, *_ in state["buildings"]:
        a, b, u = 24 + (x-x0)*n, 72 + (y-y0)*n, size*n
        roof = "#b86442" if kind == "townhall" else "#317276"
        if mode in ("building", "paused"):
            roof = "#847866"
        d.rectangle((a+2, b+5, a+u-3, b+u-2), CREAM, INK, 2)
        d.rounded_rectangle((a+1, b+1, a+u-2, b+u-7), radius=4, fill=roof, outline=INK, width=2)
        text(d, a+u//2, b+u//2-3, SIGNS.get(kind, kind[:1].upper()), 16, CREAM, "mm")


def draw(state, family, steps, limit, last):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 56, SIDE-1, 583), "#28687e")
    map_view(d, state)
    text(d, 24, 28, "INKLINE TOWN", 24)
    text(d, 225, 28, f'ISLAND   /   {state["seed"]}', 15, MINT)
    seconds = state["seconds"]
    text(d, SIDE-24, 28, f'{seconds//60:02d}m {seconds%60:02d}s    /    {steps} of {limit}', 17, GOLD, "rm")
    status = "LIMIT" if steps == limit and state["status"] == "PLAY" else state["status"]
    d.rectangle((SIDE, 0, W, 55), MINT if status == "WIN" else GOLD)
    text(d, SIDE+20, 28, NAMES[family], 21, INK)
    text(d, W-20, 28, status, 16, INK, "rm")
    text(d, SIDE+21, 85, f'YEAR {state["target"]["orders"]}    /    SCORE {state["development"]*100:.2f}', 15, MINT)
    s = progress(state)
    goals = state["target"]
    entries = [(NOUNS.get(k, k.title()), s[k], n) for k, n in goals.items() if k != "made"]
    for good, n in goals.get("made", {}).items():
        entries.append((good.title() + " / min", (state["made"] or {}).get(good, 0), n))
    y = 119
    stride = min(42, 398 // len(entries))
    for name, value, aim in entries:
        color = MINT if value >= aim else GOLD
        text(d, SIDE+21, y, name, 16)
        text(d, W-22, y, f"{value} / {aim}", 16, color, "rm")
        d.line((SIDE+22, y+13, W-22, y+13), "#375466", 3)
        if value > 0:
            d.line((SIDE+22, y+13, SIDE+22+(W-SIDE-44)*min(1, value/aim), y+13), color, 3)
        y += stride
    if len(entries) <= 7:
        y += 10
        text(d, SIDE+21, y, "IN STORAGE", 15, MINT)
        for i, good in enumerate(("wood", "planks", "stone", "tools", "fish", "smoked", "bread", "cloth")):
            x = SIDE+22 + i%4 * 75
            row = y+29 + i//4 * 59
            if row > 490:
                break
            text(d, x, row, good.title(), 14)
            text(d, x, row+20, state["stock"][good], 18, GOLD)
    if len(entries) < 5:
        text(d, SIDE+21, 456, "WORKFORCE", 15, MINT)
        c = state["census"]
        text(d, SIDE+21, 486, f'{c["employed"]} of {c["jobs"]} jobs filled', 18)
    d.line((SIDE+22, 521, W-22, 521), "#456277")
    for i, (key, value) in enumerate((("COINS", state["coins"]), ("HOMES", state["census"]["homes"]),
                                       ("APPROVAL", state["approval"]))):
        x = SIDE+22+i*100
        text(d, x, 545, key, 13, MINT)
        text(d, x, 570, value, 22)
    text(d, 24, 612, "MAYOR", 15, GOLD)
    text(d, 110, 612, last or "Found a settlement", 20)
    text(d, SIDE-24, 612, f'{s["residents"]} residents   /   {state["census"]["citizens"]} citizens', 16, CREAM, "rm")
    rank = ("Hamlet", "Village", "Town", "City")[state["rank"]]
    text(d, SIDE+22, 612, rank, 18, GOLD)
    text(d, W-22, 612, f'{state["orders"]} delivered', 16, CREAM, "rm")
    return np.array(im)
