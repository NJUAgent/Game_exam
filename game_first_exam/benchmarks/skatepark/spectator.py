"""Original moving diagram of the board, course features and native combo ledger."""

from functools import lru_cache
from math import atan2, cos, sin, pi

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, PANEL = 960, 576, 666
INK, AQUA, CORAL, MELON = "#172339", "#64e2ce", "#ff8057", "#ffe0a2"
PAPER, SLATE = "#fff7e6", "#a8bcd3"


@lru_cache(maxsize=20)
def font(size):
    return ImageFont.load_default(size=size)


def label(d, x, y, text, size=16, color=PAPER, anchor="lm"):
    d.text((x, y), text, font=font(size), fill=color, anchor=anchor)


@lru_cache(maxsize=1)
def backdrop():
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    for a, b, start, end in [(52, 171, (228, 101, 106), (255, 204, 136)),
                             (171, 495, (249, 205, 167), (214, 156, 143))]:
        for y in range(a, b):
            c = tuple(round(s + (e - s) * (y - a) / (b - a)) for s, e in zip(start, end))
            d.line((0, y, PANEL, y), c)
    d.ellipse((452, 73, 532, 153), fill="#fff1bd")
    for i in range(3):
        y = 126 + 9*i
        d.rectangle((450, y, 535, y+1+i), "#ffb97e")
    for x in range(-20, PANEL, 27):
        top = 148 - (x*43 % 44)
        d.rectangle((x, top, x+26, 170), "#bb6673")
        d.rectangle((x+5, top-5, x+17, top), "#bb6673")
        for yy in range(top+4, 150, 10):
            d.rectangle((x+5, yy, x+11, yy+3), "#ffb48a")
    for x, y, scale in [(58, 96, 1.2), (129, 118, .82), (586, 97, 1.08)]:
        d.line((x-9, 166, x, y), "#784764", 5)
        for sign in (-1, 1):
            for i in range(3):
                dx = sign * (31 - 4*i) * scale
                d.polygon([(x, y), (x+.4*dx, y-13+8*i), (x+dx, y-10+13*i),
                           (x+.5*dx, y-6+10*i)], "#784764")
    d.rectangle((0, 151, PANEL, 168), "#674769")
    d.line((0, 166, PANEL, 166), MELON, 3)
    d.rectangle((PANEL, 0, W, H), INK)
    return im


def track(im, obs, trail):
    # Isometric board marker, magnified for readability. North runs to the upper right.
    x, h, z = obs["position"]
    deck = im.crop((0, 169, PANEL, 495))
    d = ImageDraw.Draw(deck)

    def pt(a, b, y=0):
        return (round(335 + 25*(a-x-b+z)), round(210 + 13*(a-x+b-z) - 52*y))

    for i in range(-54, 55, 2):
        d.line([pt(i, -70), pt(i, 70)], "#ca937f", 1)
        d.line([pt(-70, i), pt(70, i)], "#ca937f", 1)
    for i, ((ax, _, az), (bx, _, bz)) in enumerate(zip(trail, trail[1:])):
        d.line([pt(ax, az), pt(bx, bz)], PAPER, 1+i//3)
    for a, b in [(9, 3), (4, -12.3), (0, -12.3), (-10, -12.3), (-17.5, -12.3)]:
        u, v = pt(a, b)
        d.ellipse((u-12, v-6, u+12, v+6), outline="#fff1ce", width=2)

    def mark(a, b, name):
        u, v = pt(a, b)
        if 56 < u < PANEL-56 and 0 < v < 272 and (abs(u-335) > 88 or abs(v-168) > 70):
            label(d, u, v+39, name, 13, INK, "mm")

    for name, a, b, far, near, y in [
        ("NW CURB", -22.5, -17.5, -12.6, -12, .32),
        ("LONG LEDGE", -10, 0, -12.6, -12, .45),
        ("NORTH DECK", 6, 15.4, -21.8, -19.4, .5),
    ]:
        p, q, r, s = [(a, far), (b, far), (b, near), (a, near)]
        for u, v in [(q, r), (r, s)]:
            d.polygon([pt(*u), pt(*v), pt(*v, y), pt(*u, y)], "#855269", INK)
        d.polygon([pt(*v, y) for v in (p, q, r, s)], "#76bcb3", INK, 2)
        d.line([pt(*s, y), pt(*r, y)], PAPER, 2)
        mark((a+b)/2, near, name)
    for a in (4.4, 9.6):
        d.line([pt(a, -12.3), pt(a, -12.3, .36)], INK, 6)
    rail = [pt(a, -12.3, .36) for a in (4, 10)]
    d.line(rail, INK, 9)
    d.line(rail, PAPER, 3)
    mark(7, -12.3, "FLAT RAIL")

    # Turn the board marker with the reported nose. Roll narrows its visible face.
    nx, _, nz = obs["nose"]
    yaw = atan2(nz, nx)
    f = obs["flip_progress"]
    yaw += (2 if obs["flip"] == "Tre Flip" else 1 if obs["flip"] == "Pop Shove-It" else 0)*pi*f
    roll = cos(2*pi*f) if obs["flip"] != "Pop Shove-It" else 1
    dx, dz = cos(yaw), sin(yaw)

    def board(a, b, y=h):
        return pt(x+a*dx-b*dz, z+a*dz+b*dx, y+(.18*a if obs["manual"] else 0))

    d.ellipse((287, 202, 383, 221), fill="#b17e78")
    if obs["mode"] == "grind":
        for i in range(7):
            theta = i * 2.51 + obs["ticks"] / 10
            d.line([(335, 194), (335+58*cos(theta), 194+30*sin(theta))], PAPER, 3)
    width = max(.08, abs(roll)*.52)
    corners = [(1.2, -width), (1.55, -.65*width), (1.65, 0), (1.55, .65*width),
               (1.2, width), (-1.2, width), (-1.55, .65*width), (-1.65, 0),
               (-1.55, -.65*width), (-1.2, -width)]
    shape = [board(a, b) for a, b in corners]
    d.polygon([(u, v+6) for u, v in shape], INK)
    d.polygon(shape, INK if roll >= 0 else CORAL, PAPER, 2)
    d.polygon([board(a, b) for a, b in [(.58, -.32), (1.28, 0), (.58, .32)]], AQUA)
    for a in (-.9, -.66):
        d.line([board(a, -width*.85), board(a, width*.85)], MELON, 4)
    d.ellipse((20, 18, 83, 81), INK)
    d.polygon([(39, 64), (56, 34), (77, 34), (63, 52), (60, 44)], AQUA)
    label(d, 38, 39, "N", 13, PAPER, "mm")
    d.rounded_rectangle((20, 277, 177, 308), 7, INK)
    label(d, 98, 293, f"X {x:.1f}    Z {z:.1f}", 15, MELON, "mm")
    im.paste(deck, (0, 169))


def draw(obs, family, step, limit, trail):
    im = backdrop().copy()
    track(im, obs, trail)
    d = ImageDraw.Draw(im)
    label(d, 22, 27, "GOLDEN HOUR  /  SKATEPARK", 21)
    label(d, PANEL-19, 27, family.upper(), 17, MELON, "rm")
    d.line((PANEL, 0, PANEL, H), "#44556d", 1)
    state = "BAIL" if obs["mode"] == "bail" else obs["status"]
    if step == limit and state == "PLAY":
        state = "LIMIT"
    label(d, PANEL+20, 27, "PRO    /    " + state, 16, CORAL if state in ("LIMIT", "BAIL") else AQUA)
    label(d, W-20, 27, f"{step:03d} / {limit}", 16, PAPER, "rm")
    line = obs["line"] or obs["last"]
    active = bool(obs["line"])
    score = obs["pending"] if active else obs["banked"]
    goal = obs["target"]["best"]
    left, right = PANEL+20, W-20
    label(d, left, 78, "OPEN COMBO" if active else "BANKED", 15, SLATE)
    label(d, right, 78, f"BEST  {goal:,}", 15, MELON, "rm")
    label(d, left, 119, f"{score:,}", 45, AQUA if not active else PAPER)
    label(d, right, 119, f"x{len(line)}", 25, MELON, "rm")
    d.rounded_rectangle((left, 153, right, 159), 3, fill="#43506a")
    if score:
        d.rounded_rectangle((left, 153, left+(right-left)*min(score/goal, 1), 159), 3, fill=AQUA)
    if line:
        label(d, left, 187, "AWARDS", 14, SLATE)
        label(d, right, 187, "BASE", 14, SLATE, "rm")
    else:
        target = obs["target"]
        label(d, left, 187, "FREE SKATE", 14, SLATE)
        requirements = [f"Total    {target['total']:,}", f"Best    {target['best']:,}"]
        for i, item in enumerate(requirements):
            label(d, left, 217+27*i, item, 17, PAPER)
    for i, (name, pts, _, _) in enumerate(line[-10:]):
        yy = 215 + 25*i
        label(d, left, yy, name if len(name) <= 23 else "..." + name[-20:], 15, PAPER)
        label(d, right, yy, f"+{pts}", 15, MELON, "rm")
    label(d, left, 482, f"TOTAL {obs['total']:,}", 14, SLATE)
    label(d, right, 482, f"{min(1.15, obs['idle']):.2f} / 1.15 s", 16, PAPER, "rm")
    action = obs["held"].upper()
    motion = obs["flip"] or obs["grind"] or ("Manual" if obs["manual"] else obs["mode"])
    for xx, title, value in [(22, "INPUT", action), (228, "MOTION", motion.upper()),
                             (445, "SPEED", f"{obs['speed']:.2f} m/s"),
                             (PANEL+20, "RUN BEST", f"{obs['best']:,}")]:
        label(d, xx, 516, title, 14, SLATE)
        label(d, xx, 546, value, 20, MELON if title == "INPUT" else PAPER)
    return np.array(im)
