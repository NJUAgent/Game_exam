"""Original chase-camera diagram for recording native snowboard telemetry."""

from functools import lru_cache
from math import cos, degrees, tanh

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 896, 576
SKYLINE, FEET = 182, 425
NAVY, BLUE, MUTED = "#112643", "#23466a", "#b4cee1"
ICE, MINT, SUN, RED = "#f6fcff", "#65ead1", "#ffd358", "#ff6550"


@lru_cache(maxsize=12)
def _font(size):
    return ImageFont.load_default(size=size)


@lru_cache(maxsize=1)
def _landscape():
    """Fixed layers stay in the distance. Only the reported course moves."""
    img = Image.new("RGB", (WIDTH, HEIGHT))
    d = ImageDraw.Draw(img)
    for start, end, a, b in [
        (0, SKYLINE, (40, 126, 189), (255, 225, 187)),
        (SKYLINE, HEIGHT, (255, 249, 234), (207, 231, 251)),
    ]:
        for y in range(start, end):
            c = tuple(round(i + (j - i) * (y - start) / (end - start)) for i, j in zip(a, b))
            d.line((0, y, WIDTH, y), c)
    haze = ImageDraw.Draw(img, "RGBA")
    for r in range(92, 18, -3):
        haze.ellipse((650-r, 104-r, 650+r, 104+r), (255, 237, 174, 10))
    d.ellipse((629, 83, 671, 125), fill="#fff9da")
    for x, y, w in [(69, 89, 125), (306, 121, 100), (581, 114, 169), (747, 81, 95)]:
        d.polygon([(x, y), (x+w*.42, y-3), (x+w*.5, y-8), (x+w*.62, y-4),
                   (x+w*.72, y-4), (x+w*.82, y-1), (x+w, y+2)], "#ffecd3")
    for x, y, w, shade, light in [
        (325, 94, 175, "#98adc9", "#fff1d6"), (535, 111, 118, "#8ea8c9", "#fff4df"),
        (739, 86, 201, "#6385b0", "#fff8e6"), (185, 66, 201, "#6385b0", "#fff8e6"),
        (32, 96, 222, "#486a9a", "#b4d0e8"), (879, 96, 226, "#486a9a", "#b4d0e8"),
    ]:
        peak = (x, y)
        left, right = (x-w, SKYLINE), (x+w, SKYLINE)
        d.polygon([left, peak, right], shade)
        d.polygon([peak, (x+w*.13, y+19), (x+w*.08, y+27), (x+w*.44, y+50),
                   (x+w*.38, y+45), right], light)
        d.polygon([peak, (x-w*.31, y+(SKYLINE-y)*.31), (x-w*.16, y+17),
                   (x-w*.21, y+30), (x-w*.04, y+12), (x+w*.04, y+28)], ICE)
    for x in range(0, WIDTH, 4):
        h = 5 + (x*31 % 13) * (.25 + abs(x-448)/400) + ((x-448)/96)**2
        d.polygon([(x-5, SKYLINE), (x, SKYLINE-h), (x+5, SKYLINE)], "#35597c")
    return img


def _course(d, obs, project):
    w, dist = obs["half_width"], obs["distance"]
    ridge = obs["stage"] == "ridge"
    for side in (-1, 1):
        edge = w*side
        far, near = (WIDTH/2, SKYLINE), project(edge, -3.1)[:2]
        border = WIDTH if side == 1 else 0
        d.polygon([far, near, (border, near[1]), (border, far[1])],
                  "#47668c" if ridge else "#bdd8ee")
        if ridge:
            for i, color in enumerate(("#668bac", "#86a9c7")):
                tip = (border, SKYLINE+140-79*i)
                d.polygon([far, (border, SKYLINE), tip], color)
            d.line([far, near], "#ffcd6e", width=6)
        else:
            # Pale spruce silhouettes outside the poles are landscape only.
            for i in range(24, -1, -1):
                z = i*5 + (-dist % 5)
                row = int(z + dist)//5
                x, y, s = project(edge+side*(3+cos(row*7 + side)), z)
                s *= .94 + .28*cos(2.3*row - side)
                if -2*s < x < WIDTH+2*s:
                    for b, a in ((0, 1.8), (1.2, 1.4), (2.6, .95)):
                        d.polygon([(x-s*a, y-s*b), (x, y-s*(b+2.8)),
                                   (x+s*a, y-s*b)], "#648ba4")
                        d.polygon([(x, y-s*b), (x, y-s*(b+2.8)),
                                   (x+s*a, y-s*b)], "#87b3c5")
        d.line([far, near], "#e87843" if ridge else ICE, width=2)
        for i in range(10, -1, -1):
            z = i*10 + (-dist % 10)
            x, y, s = project(edge, z)
            d.line((x, y, x, y-s*.9), NAVY, max(1, round(s*.08)))
            d.line((x, y-s*.8, x, y-s*1.1), RED, max(2, round(s*.13)))
    # Small wind-carved facets travel with the ground, independent of game RNG.
    for i in range(98):
        z = (i*11.71 - dist) % 54 - 2
        x, y, s = project(((i*47 % 97)/49 - 1)*w, z)
        u = (x - WIDTH/2)*s/1300
        d.polygon([(x, y), (x+u, y+s*.09), (x+s*.15, y+s*.03)],
                  "#c5dcec" if i % 3 else "#ffffff")


def _feature(d, kind, x, y, scale, radius, height):
    """Symbols are anchored at each object's own projected ground point."""
    r = max(2, scale * max(.2, radius))
    h = max(2, height * scale)

    def poly(color, *points):
        d.polygon([(x+a*r, y-b*h) for a, b in points], color)

    def oval(a, b, w, v, color):
        cx, cy = x+a*r, y-b*h
        d.ellipse((cx-w*r, cy-v*r, cx+w*r, cy+v*r), color)

    if kind in ("coin", "heart"):
        y -= max(height, 1) * scale
        r = max(3, .43*scale)
        h = r
        if kind == "coin":
            oval(0, 0, 1, 1, "#c46a0d")
            oval(.05, .12, .91, .91, SUN)
            oval(.05, .12, .6, .6, "#f59a1d")
            poly("#fff9bb", (0, .72), (.28, .1), (0, -.5), (-.23, .1))
        else:
            oval(0, 0, 1.35, 1.35, ICE)
            for sign in (-1, 1):
                oval(.43*sign, .3, .56, .56, "#ed3550")
            poly("#ed3550", (-.95, .1), (.95, .1), (0, -1))
        return
    poly("#acc8de", (-1, 0), (-1.8, -.13), (.12, -.06), (.9, .02))
    if kind == "tree":
        h = max(4*scale, h)
        r = max(1.1*scale, r)
        poly("#593d40", (-.16, 0), (.16, 0), (.14, .5), (-.14, .5))
        for b, a in ((.13, 1), (.34, .8), (.55, .58)):
            poly("#164356", (-a, b), (0, b+.45), (a, b))
            poly("#23757a", (0, b), (0, b+.45), (a, b))
            poly("#ebfaff", (-a*.73, b+.14), (0, b+.45), (a*.72, b+.14),
                 (.24, b+.17), (-.06, b+.095), (-.15, b+.18))
    elif kind in ("kicker", "mogul"):
        if kind == "mogul":
            oval(0, 0, 1, .26, "#a5c5de")
            poly(ICE, (-1, 0), (-.35, .85), (.3, 1), (1, 0))
            poly("#c5dcee", (-1, 0), (-.35, .85), (.3, 1), (-.35, 0))
        else:
            poly("#709fc1", (-1, 0), (-.75, 1), (.75, 1), (1, 0))
            poly(ICE, (-.94, 0), (-.7, .94), (.7, .94), (.94, 0))
            poly("#11a7b7", (-.75, .87), (-.75, 1), (.75, 1), (.75, .87))
            for b in (.15, .43):
                poly("#198dab", (-.4, b), (0, b+.22), (.4, b), (0, b+.08))
    elif kind in ("flag", "lamp"):
        h = max(h, scale*2.4)
        r = scale*.9
        d.line((x, y, x, y-h), NAVY, max(1, round(r*.11)))
        if kind == "flag":
            poly(RED, (0, 1), (1.3, .87), (0, .72))
        else:
            oval(0, 1, .34, .34, NAVY)
            oval(0, 1, .24, .24, "#fff8a1")
    elif kind == "snowman":
        h = r*2.8
        oval(0, .3, .91, .91, "#a3c6dd")
        oval(.08, .32, .81, .81, ICE)
        oval(0, .77, .59, .59, "#c5dfea")
        oval(.04, .79, .52, .52, ICE)
        oval(0, .57, .61, .16, RED)
        for a in (-.2, .2):
            oval(a, .81, .08, .08, NAVY)
        poly("#f58829", (.03, .72), (.7, .76), (0, .79))
    elif kind in ("bear", "wolf"):
        bear = kind == "bear"
        coat = "#784332" if bear else "#40587b"
        h = r*(1.7 if bear else 1.35)
        for sign in (-1, 1):
            oval(.5*sign, .27, .24, .47, NAVY)
        oval(0, .54, 1, .67, coat)
        for a in (-.49, .49):
            if bear:
                oval(a, 1.13, .22, .21, coat)
            else:
                poly(coat, (a*.4, 1), (a*1.35, 1.39), (a*1.14, .85))
        oval(0, .87, .64, .59, coat)
        oval(0, .71, .34, .24, "#f8dfbe")
        oval(0, .76, .14, .1, NAVY)
        for a in (-.27, .27):
            oval(a, .94, .075, .075, SUN)
    else:
        poly("#496587", (-1, .05), (-.76, .79), (.3, 1), (1, .39), (.85, 0))
        poly("#8ba3bd", (-.2, .04), (.3, 1), (1, .39), (.85, 0))
        poly(ICE, (-.76, .79), (.3, 1), (.73, .63), (.15, .73), (-.1, .57))


def _rider(img, x, y, obs):
    """Small antialiased cutout, with lean, airborne rotation and crash pose."""
    vx = obs["vx"]
    lift = max(0, 175*tanh(obs["height"]/4))
    d = ImageDraw.Draw(img)
    d.ellipse((x-50, y-6, x+44, y+11), fill="#86b0ce")
    if obs["grounded"] and not obs["crashed"]:
        path = [(x-vx*i*i/16, y+i*6) for i in range(14)]
        d.line(path, "#c4daea", 9)
        d.line(path, ICE, 4)
        for i in range(20):
            u = (i*17+obs["distance"]) % 19-9
            cx, cy = x+u*4-vx*2, y+((i*7+obs["distance"]) % 29)
            d.ellipse((cx-3, cy-3, cx+3, cy+3), ICE)
    sprite = Image.new("RGBA", (320, 320))
    p = ImageDraw.Draw(sprite)
    lean = 14*tanh(vx/7)
    span = 4 + 11*cos(obs["yaw"]*2)

    def limb(points, color, thickness):
        path = [(160+2*u, 258+2*v) for u, v in points]
        p.line(path, color, thickness*2, joint="curve")
        for u, v in (path[0], path[-1]):
            p.ellipse((u-thickness, v-thickness, u+thickness, v+thickness), color)

    board = [(-2*span-5, 4), (-span, 3), (span, -2), (span*2+5, -7)]
    limb(board, NAVY, 15)
    limb(board, MINT, 10)
    for sign in (-1, 1):
        foot = (sign*span, -4-2*sign)
        limb([foot, (sign*15+lean, -20), (sign*6, -34)], NAVY, 14)
        limb([foot, (sign*span+4, -4-2*sign)], "#315577", 9)
        hand = (lean+sign*39, -46-sign*lean)
        limb([(lean+sign*8, -60), hand], "#b93238", 13)
        limb([(lean+sign*8, -62), hand], RED, 9)
        limb([hand, (hand[0]+3*sign, hand[1]+2)], NAVY, 11)
    limb([(0, -35), (lean, -61)], "#bf343e", 36)
    limb([(4, -39), (4+lean, -61)], RED, 29)
    limb([(lean-3, -57), (0, -42)], "#a33235", 21)
    limb([(lean-3, -57), (0, -44)], SUN, 18)
    limb([(lean-2, -51), (1, -44)], "#fa922d", 14)
    limb([(lean-7, -56), (lean+1, -56)], NAVY, 2)
    limb([(lean, -76), (lean, -82)], NAVY, 29)
    limb([(lean+1, -80), (lean+1, -84)], "#f7fbff", 26)
    limb([(lean-13, -78), (lean+14, -80)], BLUE, 7)
    limb([(lean+7, -80), (lean+13, -80)], MINT, 5)
    angle = -lean*.7 if obs["grounded"] else degrees(obs["pitch"])
    if obs["crashed"]:
        angle = 85
    if abs(angle) > .2:
        sprite = sprite.rotate(angle, resample=Image.Resampling.BILINEAR)
    bottom = -31 if obs["crashed"] and lift < 40 else round(lift)
    sprite = sprite.resize((160, 160), Image.Resampling.BILINEAR)
    img.paste(sprite, (round(x)-80, round(y)-129-bottom), sprite)


def _hud(d, obs, family, steps, limit):
    def label(x, y, value, size=16, color=ICE, anchor="lm"):
        d.text((x, y), str(value), fill=color, font=_font(size), anchor=anchor)

    d.rectangle((0, 0, WIDTH, 51), NAVY)
    d.polygon([(18, 36), (32, 13), (46, 36), (37, 36), (32, 27), (27, 36)], MINT)
    d.polygon([(43, 23), (51, 36), (46, 36), (40, 27)], SUN)
    label(62, 25, "WOLF RIDGE", 21)
    label(225, 25, family.replace("_", " ").title(), 19, MINT)
    label(503, 25, obs["stage"].upper(), 15, SUN)
    label(629, 25, f"STEP   {steps} / {limit}", 15, MUTED)
    status = obs["status"]
    if status == "PLAY":
        status = "LIMIT" if steps >= limit else "CRASH" if obs["crashed"] else "PLAY"
    label(875, 25, status, 17, MINT if status in ("WIN", "PLAY") else RED, "rm")
    d.rounded_rectangle((19, 421, 155, 478), 10, NAVY)
    label(32, 439, f"{obs['speed']*3.6:.0f} km/h", 19)
    label(32, 463, f"COMBO  {obs['combo']:g}", 13, SUN)
    if obs.get("avalanche") is not None:
        d.rounded_rectangle((697, 442, 876, 478), 10, NAVY)
        label(786, 460, f"AVALANCHE   {obs['avalanche']:.0f} m", 14, SUN, "mm")
    d.rectangle((0, 495, WIDTH, HEIGHT), NAVY)
    goals = obs["target"]
    for x, width, key, title, color in [
        (21, 212, "distance", "DISTANCE", MINT), (256, 121, "hp", "HEALTH", RED),
        (400, 114, "coins", "COINS", SUN), (537, 151, "best", "BEST TRICK", MINT),
        (712, 163, "points", "SCORE", MINT),
    ]:
        value, goal = obs[key], goals.get(key) or 0
        label(x, 512, title, 13, MUTED)
        label(x, 538, str(int(value)) + (" m" if key == "distance" else ""), 21)
        if goal:
            label(x+width, 539, f"min {goal:g}", 13, MINT if value >= goal else MUTED, "rm")
        d.rounded_rectangle((x, 558, x+width, 562), 2, BLUE)
        cap = 100 if key == "hp" else goal
        if cap and value > 0:
            end = x + width * min(1, value/cap)
            d.rounded_rectangle((x, 558, end, 562), min(2, (end-x)/2), color)
        if key == "hp" and goal:
            pos = x + width*goal/100
            d.line((pos, 555, pos, 565), ICE, 2)


def draw(obs, family, steps, limit):
    """Return a read-only reconstruction for the audit video in RGB uint8."""
    img = _landscape().copy()
    d = ImageDraw.Draw(img)
    camera_x = .84*obs["x"]

    def project(x, ahead):
        k = 9 / (9 + ahead)
        return WIDTH/2 + (x-camera_x)*68*k, SKYLINE + (FEET-SKYLINE)*k, 68*k

    _course(d, obs, project)
    for kind, x, z, radius, height in sorted(obs["objects"], key=lambda row: -row[2]):
        if z < 0:
            continue
        u, v, scale = project(x, z)
        margin = scale * max(2, radius)
        if -margin < u < WIDTH+margin:
            _feature(d, kind, u, v, scale, radius, height)
    u, v, _ = project(obs["x"], 0)
    _rider(img, u, v, obs)
    _hud(d, obs, family, steps, limit)
    return np.asarray(img)
