"""Independent scorecard and course diagram built from public observations."""

from functools import lru_cache
import json
from math import atan2, cos, hypot, pi, sin
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK, PAPER = "#0c3432", "#fff8d9"
GOLD, MINT, CORAL = "#ffce55", "#9ce7ce", "#ff6c45"
WIDTH, HEIGHT, EDGE = 960, 576, 668


@lru_cache(maxsize=20)
def font(size):
    return ImageFont.load_default(size=size)


def text(d, x, y, label, size=16, color=PAPER, anchor="lm"):
    d.text((x, y), label, fill=color, font=font(size), anchor=anchor)


def disc(d, x, y, r, color):
    d.ellipse((x-r, y-r, x+r, y+r), color)


def projection(course):
    # Rotate long, narrow holes into the landscape recording.
    angle = 1.02 if course["cup"][0] == 0 else -.11
    c, s = cos(angle), sin(angle)

    def rotate(p):
        x, h, z = p
        return x*c-z*s, .85*(z*c+x*s)-.58*h

    points = [rotate(p) for _, start, end in course["tiles"] for p in (start, end)]
    points.append(rotate(course["tee"]))
    xs, ys = zip(*points)
    scale = min(596 / (max(xs)-min(xs)+8), 420 / (max(ys)-min(ys)+8))
    midx, midy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2

    def project(p):
        x, y = rotate(p)
        return (round(EDGE/2 + scale*(x-midx)), round(300 + scale*(y-midy)))

    return project, scale, angle


def path(tile, a, b):
    if tile.startswith("turn_90"):
        x, y, z = a
        dx, dz = b[0]-x, b[2]-z
        cx, cz = x+(dx-dz)/2, z+(dx+dz)/2
        start = atan2(z-cz, x-cx)
        r = hypot(z-cz, x-cx)
        return [(cx+r*cos(start+i*pi/32), y, cz+r*sin(start+i*pi/32)) for i in range(17)]
    return [a, b]


def scenery(d, project, scale, course):
    rng = Random(42)
    for i in range(700):
        x, y = rng.randrange(EDGE), rng.randrange(64, 528)
        d.line([(x, y), (x+2, y-3)], rng.choice(["#3b8362", "#276a58"]), 2)
    for i in range(39):
        x, y = rng.randrange(-20, EDGE+20), rng.randrange(78, 522)
        r = rng.randrange(9, 27)
        for dx, dy, k, color in [(4, 7, 1, "#205a49"), (0, 0, 1, "#174f3d"),
                                 (0, -4, .96, "#32874b"), (-3, -8, .76, "#59a44f"),
                                 (-6, -11, .4, "#7bb857")]:
            disc(d, x+dx, y+dy, r*k, color)
    for name, p in course["obstacles"]:
        if "pond" not in name and "lagoon" not in name:
            continue
        x, y = project(p)
        w = scale * (6 if "lagoon" in name or course["cup"][0] == 0 else 3.5)
        for r, color in [(w+3, "#9ab96d"), (w, "#178795"), (w-4, "#36bec2")]:
            d.ellipse((x-r, y-r*.85, x+r, y+r*.85), color)
        for i in range(22):
            a, b = rng.uniform(-.63, .55)*w, rng.uniform(-.5, .5)*w
            d.line((x+a, y+b, x+a+9, y+b), "#a2e4cc", 2)


def green(d, course, project, scale):
    segments = [(kind, [project(p) for p in path(kind, a, b)])
                for kind, a, b in course["tiles"] if kind != "gap"]

    lips = {project(p) for j, (kind, a, b) in enumerate(course["tiles"]) if kind == "gap"
            for p in (a, course["tiles"][j+1][1])}

    def stroke(points, r, dye, dy=0):
        line = [(x, y+dy) for x, y in points]
        d.line(line, dye, 2*r, joint="curve")
        for i in (0, -1):
            if points[i] not in lips:
                disc(d, *line[i], r, dye)

    for radius, color, dy in [(3.16, "#175040", 7), (3.06, "#945b32", 4),
                               (3.0, "#f7c780", 0), (2.68, "#706e40", 0)]:
        for _, points in segments:
            stroke(points, round(radius*scale), color, dy)
    for i, (kind, points) in enumerate(segments):
        turf = "#a0cf57" if "ramp" in kind else ("#73c65a", "#82cf63")[i % 2]
        stroke(points, round(2.58*scale), turf)
        if "split" in kind:
            a, b = points[0], points[-1]
            island = [(int(u*a[0]+(1-u)*b[0]), int(u*a[1]+(1-u)*b[1])) for u in (.3, .7)]
            stroke(island, round(.9*scale), "#bf7940")
            stroke(island, round(.75*scale), "#ffda80")
        if "ramp" in kind:
            a, b = points[0], points[-1]
            length = hypot(a[0]-b[0], a[1]-b[1])
            dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
            for j in range(1, 7):
                x = (a[0]*(7-j)+b[0]*j)/7
                y = (a[1]*(7-j)+b[1]*j)/7
                r = 2.12*scale
                d.line((x-dy*r, y+dx*r, x+dy*r, y-dx*r), "#c1e374", 2)
    for name, p in course["obstacles"]:
        x, y = project(p)
        if "bumper" in name:
            dye = "#4088c3" if "blue" in name else GOLD if "yellow" in name else CORAL
            for r, color in [(8, "#32564a"), (7, PAPER), (5, dye)]:
                disc(d, x, y, r, color)
        if "booster" in name:
            x0, y0 = project(course["tee"])
            forward = 1 if x > x0 and course["cup"][0] == 0 else -1
            u, v = project([p[0], p[1], p[2]-forward*3])
            t = atan2(v-y, u-x)
            for shift in (-6, 2, 10):
                d.line([(x+a*cos(t)-b*sin(t), y+a*sin(t)+b*cos(t))
                        for a, b in ((shift-6, -9), (shift, 0), (shift-6, 9))],
                       "#fee668", 4)
    x, y = project(course["tee"])
    disc(d, x, y, 8, INK)
    disc(d, x, y, 6, MINT)
    x, y = project(course["cup"])
    disc(d, x, y, 11, "#def09c")
    disc(d, x, y, 8, INK)
    d.line((x, y-4, x, y-52), "#903f26", 4)
    d.line((x-1, y-4, x-1, y-52), PAPER, 2)
    d.polygon([(x, y-51), (x+31, y-42), (x, y-32)], "#d53f30")
    d.polygon([(x, y-51), (x+29, y-42), (x, y-39)], CORAL)


@lru_cache(maxsize=5)
def background(details):
    course = json.loads(details)
    project, scale, angle = projection(course)
    im = Image.new("RGB", (WIDTH, HEIGHT), "#2e7757")
    d = ImageDraw.Draw(im)
    scenery(d, project, scale, course)
    green(d, course, project, scale)
    d.rectangle([0, 0, WIDTH, 64], INK)
    d.rectangle([0, 526, WIDTH, HEIGHT], INK)
    d.rectangle([EDGE, 0, WIDTH, HEIGHT], INK)
    text(d, 24, 32, "MINI GOLF MANIA", 21, GOLD)
    text(d, EDGE-23, 32, course["name"], 22, PAPER, "rm")
    x, y = 47, 119
    disc(d, x, y, 26, INK)
    d.line((x, y, x+7*sin(angle), y-7*cos(angle)), MINT, 3)
    text(d, x+16*sin(angle), y-16*cos(angle), "N", 14, GOLD, "mm")
    return im


def draw(state, step, limit, trail):
    course = state["map"]
    project, _, _ = projection(course)
    im = background(json.dumps(course)).copy()
    d = ImageDraw.Draw(im)
    if len(trail) > 1:
        points = [project(p) for p in trail]
        d.line(points, "#54875a", 4)
        d.line(points, "#fff5ad", 2)
    for hub, rotation in state["windmills"]:
        x, y = project(hub)
        for i in range(4):
            t = rotation+i*pi/2
            blade = [(x+a*cos(t)-b*sin(t), y+a*sin(t)+b*cos(t))
                     for a, b in [(0, 0), (21, -6), (27, 4), (8, 5)]]
            d.polygon(blade, PAPER if i % 2 else CORAL, INK)
        disc(d, x, y, 5, INK)
        disc(d, x, y, 3, GOLD)
    x, y = project(state["ball"])
    if state["status"] == "SUNK":
        for r in (16, 22, 30):
            d.ellipse((x-r, y-r, x+r, y+r), outline=GOLD, width=2)
    disc(d, x+2, y+3, 9, "#2b6141")
    disc(d, x, y, 9, INK)
    disc(d, x, y, 7, "#cfefeb")
    disc(d, x-2, y-2, 5, "white")
    d.rectangle([EDGE, 0, WIDTH, HEIGHT], INK)
    x0, x1 = EDGE+26, WIDTH-26
    text(d, x0, 35, "SCORECARD", 16, MINT)
    text(d, x1, 35, f'PAR  {course["par"]}', 17, GOLD, "rm")
    d.line((x0, 64, x1, 64), "#35735f", 2)
    text(d, x0, 99, "STROKES", 15, MINT)
    text(d, x0, 147, str(state["strokes"]), 58)
    text(d, x1, 149, f'LIMIT   {state["stroke_limit"]}', 22, PAPER, "rm")
    status = {"SUNK": f'IN THE CUP   {state["score"]:.0%}' , "LOSS": "OUT OF STROKES"}.get(state["status"])
    if not status:
        status = "ON THE MOVE" if state["mode"] == "moving" else "READY TO PUTT"
    d.rounded_rectangle((x0, 194, x1, 236), fill=CORAL if state["status"] == "LOSS" else GOLD, radius=10)
    text(d, (x0+x1)/2, 215, status, 18, INK, "mm")
    ball, cup = state["ball"], course["cup"]
    dist = hypot(ball[0]-cup[0], ball[2]-cup[2])
    for n, (label, value) in enumerate([("TO CUP", f"{dist:.1f} m"),
                                         ("SPEED", f'{hypot(*state["velocity"]):.1f} m/s'),
                                         ("RESPAWNS", str(len(state["hazards"])))]):
        text(d, x0, 278+n*43, label, 15, MINT)
        text(d, x1, 278+n*43, value, 21, PAPER, "rm")
    d.line((x0, 403, x1, 403), "#35735f", 2)
    shot = state["lastShot"]
    pct = shot["power"] if shot else 0
    text(d, x0, 438, "LAST PULL", 15, MINT)
    text(d, x1, 438, f'{pct}%', 23, PAPER, "rm")
    d.rounded_rectangle((x0, 468, x1, 479), fill="#356f5e", radius=5)
    if pct:
        d.rounded_rectangle((x0, 468, x0+round((x1-x0)*pct/100), 479), fill=GOLD, radius=5)
    text(d, x0, 509, "AIM", 15, MINT)
    text(d, x1, 509, f'{shot["angle"]} deg' if shot else "-", 18, PAPER, "rm")
    text(d, 24, 550, f'DECISION   {step} / {limit}', 16)
    text(d, EDGE-22, 550, f'{state["frames"]/60:.2f} s   GAME TIME', 16, MINT, "rm")
    return np.asarray(im)
