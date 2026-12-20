"""Original side elevation of the incident, from public aircraft and window data."""

from functools import lru_cache
from math import sin

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, TOP = 1248, 672, 60
INK, PANEL, LINE = "#101a2d", "#18273c", "#31435b"
WHITE, MUTED, AQUA = "#fff8e6", "#adbed0", "#74e3ff"
GOLD, RED, GREEN = "#ffc570", "#ff725a", "#79eac0"


@lru_cache(maxsize=24)
def font(size):
    return ImageFont.load_default(size=size)


def text(d, p, value, size=16, colour=WHITE, anchor="lm"):
    d.text(p, value, font=font(size), fill=colour, anchor=anchor)


@lru_cache(maxsize=1)
def town(blocks):
    im = Image.new("RGB", (960, 540), INK)
    d = ImageDraw.Draw(im)
    for y in range(415):
        f = min(1, y/330)
        c = tuple(round(a+f*(b-a)) for a, b in zip((30, 46, 83), (230, 130, 118)))
        d.line((0, y, 960, y), c)
    for i in range(130):
        x, y = (i*53+46) % 960, (i*131+i*i) % 165
        d.point((x, y), "#d0cde0")
    d.ellipse((764, 74, 864, 174), "#ffe8b2")
    for h in (118, 129, 144):
        d.line((766, h, 862, h), "#e4a19e", 2)
    for height, shift, colour in ((155, 23, "#805578"), (200, 89, "#514b71"), (256, 7, "#303953")):
        points = [(i, height+60*sin((i+shift)/118)+((i*37+shift) % 61)) for i in range(0, 990, 32)]
        d.polygon([(0, 460), *points, (960, 460)], colour)
    for i in range(52):
        x, y = i*19, 307 + (i*71 % 97)
        d.rectangle((x, y, x+19, 470), "#293047")
        for k in range(7):
            if (i+k) % 3:
                d.rectangle((x+4, y+6+k*13, x+6, y+10+k*13), "#b78676")
    windows = []
    for n, (left, width, base, dh, floors, cols) in enumerate(blocks):
        right, roof = left+width, base-(floors+.45)*dh
        d.rectangle((left, roof, right, 470), "#162137", "#36435b", 2)
        d.rectangle((left+width*.15, roof-8, left+width*.31, roof), INK)
        d.line((left-2, roof, right+2, roof), "#9a7991", 3)
        dw = width/cols
        for row in range(floors):
            y = base-(row+.5)*dh
            d.line((left+2, y-dh*.5, right-2, y-dh*.5), LINE)
            for col in range(cols):
                x = left+(col+.5)*dw
                r = (x-.28*dw, y-.28*dh, x+.28*dw, y+.28*dh)
                windows.append(r)
                c = (GOLD, "#ffe2a1", "#51607b", "#364563", "#f0ac76")[(n+row*7+col*11) % 5]
                d.rectangle(r, c)
                d.line((x, r[1], x, r[3]), INK, 2)
    d.rectangle((0, 470, 960, 491), "#4d5261")
    for x in range(5, 960, 46):
        d.line((x, 481, x+23, 481), "#a6a7a4", 2)
    d.rectangle((0, 492, 960, 540), "#154669")
    d.line((0, 492, 960, 492), AQUA, 2)
    return im, windows


def aircraft(d, s):
    x, y = s["heli"]
    bx, by = s["bucket"]
    bw, bh = s["size"]
    for px, py in s["drops"]:
        d.line((px, py-4, px, py+2), AQUA, 3)
    d.line((x, y+8, bx, by), WHITE, 2)
    d.rectangle((bx-bw/2, by-bh/2, bx+bw/2, by+bh/2), INK, WHITE, 2)
    if s["water"]:
        fill = (bh-4)*s["water"]/s["capacity"]
        d.rectangle((bx-bw/2+2, by+bh/2-2-fill, bx+bw/2-2, by+bh/2-2), AQUA)
    sign = -1 if s["velocity"][0] < -.4 else 1

    def point(a, b):
        return x+a*sign, y+b

    d.polygon([point(-10, 2), point(-47, -4), point(-53, -17),
               point(-46, -17), point(-39, -10), point(-9, -8)], GOLD, INK)
    d.line((x, y-20, x, y), INK, 4)
    d.line((x-36, y-19, x+36, y-19), WHITE, 2)
    d.line((x-19, y+15, x+23, y+15), INK, 3)
    for side in (-1, 1):
        d.line((x+11*side, y+5, x+11*side, y+15), INK, 3)
    d.rounded_rectangle((x-24, y-12, x+24, y+11), 10, GOLD, INK, 2)
    d.polygon([point(6, -9), point(16, -9), point(22, 0), point(6, 0)], "#23638a")
    d.line((x-21, y+4, x+21, y+4), RED, 4)
    d.rectangle((x-3, y-10, x+3, y-5), INK)
    if s["smoke"]:
        text(d, (x+30, y+14), "SMOKE", 13, WHITE)


def scene(s):
    base, windows = town(tuple(tuple(b) for b in s["buildings"]))
    im = base.copy()
    d = ImageDraw.Draw(im)
    for i in range(65):
        x, y = (i*107+s["ticks"]//3) % 960, 498+(i*19 % 41)
        d.line((x, y, x+16, y), "#37779a", 2)
    for idx in s["wet"]:
        d.rectangle(windows[idx], "#307eba", AQUA)
    for idx in s["ruins"]:
        x, y, u, v = windows[idx]
        d.rectangle((x, y, u, v), "#070f1d")
        d.line((x, y, u, v), "#6b6881", 2)
        d.line((x, v, u, y), "#6b6881", 2)
    for fire in s["fires"]:
        x, y, heat = fire["x"], fire["y"], fire["heat"]
        h = 16+22*heat
        if heat > .45:
            for k in range(4):
                r = 4+2*k
                a, b = x+s["wind"]*11*k, y-h-13*k
                d.ellipse((a-r, b-r, a+r, b+r), "#514257")
        d.polygon([(x-12, y+6), (x-9, y-12), (x-5, y-5), (x, y-h),
                   (x+7, y-5), (x+11, y-11), (x+11, y+6)], "#ff582c", "#ffb343", 2)
        d.polygon([(x-6, y+5), (x, y-h*.52), (x+6, y+5)], "#fff08b")
    for key, colour in (("crew", RED), ("supply", GREEN)):
        actor = s[key]
        if not actor:
            continue
        x = actor["x"]
        d.rectangle((x, 458, x+89, 470), colour, INK)
        d.rectangle((x+59, 441, x+85, 462), colour, INK)
        d.rectangle((x+66, 446, x+84, 453), INK)
        for u in (x+18, x+72):
            d.ellipse((u-6, 465, u+6, 477), INK, WHITE)
        if key == "crew":
            d.rectangle((x, 447, x+55, 464), RED, INK)
            text(d, (x+27, 456), "CREW", 12, WHITE, "mm")
        elif actor["phase"] != "leaving":
            d.rectangle((x+10, 440, x+54, 458), INK, GREEN, 2)
            text(d, (x+32, 449), "240 L", 12, GREEN, "mm")
    aircraft(d, s)
    return im


def draw(s, family, step, limit):
    im = Image.new("RGB", (W, H), INK)
    im.paste(scene(s), (0, TOP))
    d = ImageDraw.Draw(im)
    for k in range(3):
        x = 23+12*k
        d.polygon([(x, 42), (x+9, 18), (x+17, 18), (x+8, 42)], (RED, GOLD, AQUA)[k])
    text(d, (78, 31), "HOT PROPERTY", 24)
    text(d, (310, 31), family.upper(), 17, GOLD)
    text(d, (735, 31), f'LEVEL  {s["level"]}', 16, MUTED)
    text(d, (939, 31), f'{s["ticks"]/60:.2f} s', 19, WHITE, "rm")
    d.rectangle((960, 0, W, H), PANEL)
    left, right = 983, W-23
    status = "LIMIT" if s["status"] == "PLAY" and step == limit else s["status"]
    text(d, (left, 31), status, 18, GREEN if status in ("WIN", "PLAY") else RED)
    text(d, (right, 31), f"{step} / {limit}", 17, WHITE, "rm")
    d.line((0, TOP-1, W, TOP-1), LINE)
    text(d, (left, 93), "PROPERTY SAVED", 14, MUTED)
    text(d, (left, 133), f'{s["saved"]/1000:.2f} M EUR', 32, GREEN)
    text(d, (left, 174), "Lost", 16, MUTED)
    text(d, (right, 174), f'{s["lost"]/1000:.2f} M EUR', 17, RED, "rm")
    for j, (label, key, full, colour) in enumerate([("Bucket", "water", s["capacity"], AQUA),
                                                    ("Aircraft", "hp", 100, GOLD)]):
        y = 222+55*j
        text(d, (left, y), label, 16)
        text(d, (right, y), f'{s[key]:.0f} / {full} '+("L" if not j else "HP"), 17, colour, "rm")
        d.rounded_rectangle((left, y+17, right, y+23), 3, LINE)
        if s[key]:
            d.rounded_rectangle((left, y+17, left+(right-left)*s[key]/full, y+23), 3, colour)
    text(d, (left, 338), "MISSION", 14, MUTED)
    text(d, (1152, 338), "NOW", 14, MUTED, "rm")
    text(d, (right, 338), "GOAL", 14, MUTED, "rm")
    keys = {"extinguished": "Fires out", "active": "Active fires", "hp": "HP", "level": "Level",
            "capacity": "Bucket size", "river_litres": "River intake", "water": "Water left",
            "height_y": "Flight Y", "lost": "Lost (k EUR)", "saved": "Saved (k EUR)"}
    for i, (field, bound) in enumerate(s["target"].items()):
        key = field.removeprefix("max_")
        val = s[key]
        upper = key != field
        ok = val <= bound if upper else val >= bound
        op = "<=" if upper else ">="
        y = 370+i*30
        text(d, (left, y), keys[key], 15)
        text(d, (1152, y), f"{val:.0f}", 15, GREEN if ok else GOLD, "rm")
        text(d, (right, y), f"{op}{bound}", 14, MUTED, "rm")
    text(d, (left, 536), "AT RISK", 15, MUTED)
    text(d, (right, 536), f'{s["at_risk"]/1000:.2f} M EUR', 17, GOLD, "rm")
    text(d, (left, 572), "RESCUE SCORE", 15, MUTED)
    text(d, (right, 572), f'{s["rescue_score"] * 100:.2f} / 100', 17, GREEN, "rm")
    d.line((0, 600, W, 600), LINE)
    for x, label, value, colour in [
        (22, "INPUT", (s["held"] or "READY").upper(), GOLD),
        (358, "BUCKET CENTRE", f'{s["bucket"][0]:.0f}, {s["bucket"][1]:.0f}', WHITE),
        (552, "WIND", f'{s["wind"]:+.2f}', AQUA),
        (672, "ACTIVE", str(s["active"]), RED),
        (794, "FIRES OUT", str(s["extinguished"]), GREEN),
        (left, "RIVER INTAKE", f'{s["river_litres"]:.1f} L', AQUA)
    ]:
        text(d, (x, 619), label, 13, MUTED)
        text(d, (x, 646), value, 18, colour)
    return np.array(im)
