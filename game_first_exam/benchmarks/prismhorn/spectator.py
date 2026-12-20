"""An independent optical diagram built from the public observation."""

from functools import lru_cache
from math import cos, sin, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK, PANEL, GRID = "#0b1424", "#132139", "#23405a"
TEXT, MUTED, SUN = "#f3f6fa", "#a3bbd1", "#ffcf79"
RED, GREEN, BLUE = "#ff7e81", "#67efba", "#65cafa"
W, H, SIDE = 1120, 640, 840


@lru_cache(maxsize=20)
def font(size):
    return ImageFont.load_default(size=size)


def title(d, p, text, size=16, colour=TEXT, anchor="lm"):
    d.text(p, text, font=font(size), fill=colour, anchor=anchor)


def circle(d, x, y, r, fill=None, outline=None, width=1):
    d.ellipse((x-r, y-r, x+r, y+r), fill, outline, width)


def polygon(x, y, n, radius, angle=0):
    return [(x+radius*cos(angle+i*tau/n), y+radius*sin(angle+i*tau/n)) for i in range(n)]


@lru_cache(maxsize=1)
def field():
    im = Image.new("RGB", (SIDE, 504), INK)
    d = ImageDraw.Draw(im)
    for i in range(504):
        v = 1-abs(i-235)/300
        d.line((0, i, SIDE, i), (11, int(21+16*v), int(42+19*v)))
    for y in range(0, 505, 84):
        d.line((15, y, SIDE, y), "#223652")
    for x in range(16, SIDE, 84):
        d.line((x, 0, x, 504), "#223652")
        for y in range(0, 505, 84):
            d.line((x-3, y, x+3, y), "#3f5773")
            d.line((x, y-3, x, y+3), "#3f5773")
    for i in range(143):
        x, y = (i*1013+23) % SIDE, (47*i*i+61*i) % 504
        d.point((x, y), "#587694")
    for x in (142, 486):
        for y in range(54, 450, 8):
            d.line((x, y, x, y+3), "#40617a")
    for y in (54, 450):
        for x in range(142, 486, 8):
            d.line((x, y, x+3, y), "#40617a")
    return im


def diagram(s):
    im = field().copy()
    d = ImageDraw.Draw(im, "RGBA")

    def point(x, y):
        return round(16+.84*x), round(.84*y)

    u, v = point(*s["horn"])
    sx, sy = point(*s["sun"])
    for r in (62, 46, 33):
        circle(d, sx, sy, r, (255, 201, 112, 16))
    circle(d, sx, sy, 19, SUN)
    d.line((sx, sy, u, v), SUN, 2)
    flare = s["reach"] > 300 + 78 * s["upgrades"]["REACH"]
    palette = dict(UNMAKE=RED, GROW=GREEN, CHILL=BLUE, MEND="#c63fea",
                   SCRY="#6860e4", WAKE=SUN, FORGE="#ed822b")
    for a, band in zip(s["angles"], s["bands"]):
        colour = palette[band]
        end = (u+cos(a)*.84*s["reach"], v+sin(a)*.84*s["reach"])
        d.line([(u, v), end], colour+"24", 22 if flare else 13)
        d.line([(u, v), end], colour, 5 if flare else 3)
        circle(d, *end, 4, colour)
    for b in s["blooms"]:
        x, y = point(b["x"], b["y"])
        circle(d, x, y, 20, INK, "#425673")
        for xx, yy in polygon(x, y, 6, 8):
            circle(d, xx, yy, 4.5, GREEN if b["hp"] > 1 else SUN)
        circle(d, x, y, 4, TEXT)
        if b["growth"]:
            d.arc((x-20, y-20, x+20, y+20), -90, 360*b["growth"]-90, SUN, 3)
    for b in s["blights"]:
        x, y = point(b["x"], b["y"])
        r = b["radius"] + 2
        colour = BLUE if b["chilled"] else RED
        d.polygon(polygon(x, y, 4, r), INK, colour, 2)
        circle(d, x, y, 4, colour)
        d.line((x-11, y-r-4, x+11, y-r-4), INK, 3)
        d.line((x-11, y-r-4, x-11+22*min(1, b["hp"]/3.6), y-r-4), colour, 3)
    circle(d, u, v, 24 if flare else 21, INK, SUN if flare else TEXT, 2)
    a = s["angles"][s["bands"].index("GROW")]
    tip, left, right = polygon(u, v, 3, 16, a)
    for p, q, colour in [(tip, left, BLUE), (left, right, GREEN), (right, tip, RED)]:
        d.polygon([(u, v), p, q], colour)
    title(d, (24, 26), f'WAVE  {s["wave"]:02d}' , 14, MUTED)
    title(d, (SIDE-20, 26), f'{s["remaining"]:.2f} s', 18, TEXT, "rm")
    return im


def market(d, s):
    shop = s["shop"]
    title(d, (45, 115), "THE PRISM", 32)
    title(d, (795, 115), "WAVE  01   /   CLEARED", 18, GREEN, "rm")
    for i, (name, level) in enumerate(s["upgrades"].items()):
        y = 185+50*i
        d.line((45, y+25, 795, y+25), GRID)
        title(d, (52, y), str(i+1), 18, MUTED)
        title(d, (98, y), name, 18)
        title(d, (480, y), f"Level {level}", 17, GREEN if level else MUTED)
        title(d, (790, y), str(shop["prices"][i] or "MAX"), 18, SUN, "rm")
    title(d, (52, 435), "6", 18, MUTED)
    title(d, (98, 435), shop["next_band"] or "COMPLETE", 18, BLUE)
    title(d, (790, 435), str(shop["band_price"] or "MAX"), 18, SUN, "rm")
    title(d, (50, 505), "   /   ".join(s["bands"]), 18, GREEN)


def draw(s, family, step, limit):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    if s["screen"] == "play":
        im.paste(diagram(s), (0, 64))
    else:
        market(d, s)
    for i, c in enumerate((RED, GREEN, BLUE)):
        x = 24+10*i
        d.line((x, 43, x+9, 20), c, 5)
    title(d, (77, 33), "PRISMHORN", 25)
    title(d, (SIDE-22, 33), family.upper(), 18, SUN, "rm")
    d.rectangle((SIDE, 0, W, H), PANEL)
    left, right = SIDE+23, W-22
    status = "LIMIT" if step == limit and s["status"] != "FINISHED" else s["status"]
    title(d, (left, 33), status, 18, RED if status == "LIMIT" else GREEN)
    title(d, (right, 33), f"{step} / {limit}", 17, TEXT, "rm")
    d.line((0, 63, W, 63), GRID)
    title(d, (left, 108), "LIGHT", 15, MUTED)
    title(d, (left, 148), str(s["light"]), 45, SUN)
    counters = [("Cleared", s["cleared"], s["target"]["waves"], GREEN),
                ("Earned", sum(s["earnings"]), s["target"]["light"], SUN),
                ("Score", round(s["score"] * 100, 1), 100, BLUE)]
    for j, (name, value, target, colour) in enumerate(counters):
        y = 218 + j * 72
        title(d, (left, y), name, 18)
        title(d, (right, y), f"{value} / {target}", 18, colour, "rm")
        d.rounded_rectangle((left, y+22, right, y+29), 3, GRID)
        if value:
            end = left + (right-left)*min(1, value/target)
            d.rounded_rectangle((left, y+22, end, y+29), 3, colour)
    for i, key in enumerate(("popped", "killed", "vigour")):
        title(d, (left, 443 + i*36), key.upper(), 16, MUTED)
        title(d, (right, 443 + i*36), f"{s[key]:.3g}", 18, TEXT, "rm")
    d.line((0, 568, W, 568), GRID)
    title(d, (24, 603), "INPUT", 14, MUTED)
    title(d, (92, 603), (s["held"] or "READY").upper(), 19)
    if "spread" in s:
        title(d, (460, 603), f'SPREAD    {s["spread"]:.3f} rad', 16, MUTED)
        title(d, (820, 603), f'REACH    {s["reach"]}', 16, MUTED, "rm")
    title(d, (left, 603), "GAME TIME", 14, MUTED)
    title(d, (right, 603), f'{s["ticks"]/60:.2f} s', 18, TEXT, "rm")
    return np.array(im)
