"""An orthographic replay chart drawn from the public Sky Isles observation."""

from functools import lru_cache
from math import cos, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = (1056, 640)
INK, DEEP, PALE, PAPER = "#193654", "#142C48", "#ACC7DA", "#FFFBEA"
GOLD, AQUA = "#FFCD6B", "#5DE1BD"
COLORS = {"sun": GOLD, "leaf": "#FCA893", "moon": AQUA,
          "wave": "#80DAFF", "star": "#CCB1FF"}
GOALS = {'meadow': '3 islands + portal', 'sun': '4 islands + portal', 'leaf': '5 islands + portal', 'harmony': '6 islands + portal', 'stars': '7 islands + portal'}


def project(x, y, z):
    return round(376 + 9.6*x), round(373 + 7.1*z - 3.6*y)


@lru_cache(maxsize=24)
def font(size):
    return ImageFont.load_default(size=size)


class Chart:
    """Work in screen pixels, antialias the static artwork once per scene."""
    def __init__(self, image, scale):
        self.d = ImageDraw.Draw(image)
        self.scale = scale

    def points(self, coords):
        return [(round(x*self.scale), round(y*self.scale)) for x, y in coords]

    def line(self, coords, color, width=1):
        self.d.line(self.points(coords), color, width*self.scale, joint="curve")

    def poly(self, coords, color):
        self.d.polygon(self.points(coords), color)

    def oval(self, x, y, w, h, color):
        self.d.ellipse(self.points([(x-w, y-h), (x+w, y+h)]), color)

    def text(self, x, y, s, color=PAPER, size=16, anchor="lm"):
        self.d.text((x*self.scale, y*self.scale), s, color,
                    font=font(size*self.scale), anchor=anchor)

    def icon(self, x, y, name):
        self.oval(x, y, 13, 13, INK)
        self.oval(x, y, 11, 11, COLORS[name])
        if name == "sun":
            self.oval(x, y, 4, 4, INK)
            for i in range(8):
                self.line([(x+r*cos(i*tau/8), y+r*sin(i*tau/8)) for r in (6, 8)], INK, 2)
        elif name == "moon":
            self.oval(x, y, 7, 7, INK)
            self.oval(x+3, y-2, 6, 6, COLORS[name])
        elif name == "leaf":
            self.poly([(x-6, y+4), (x-5, y-3), (x+6, y-7), (x+5, y+3), (x, y+6)], INK)
            self.line([(x-5, y+5), (x+2, y-2)], COLORS[name])
        elif name == "star":
            self.poly([(x+r*sin(i*tau/10), y-r*cos(i*tau/10))
                       for i in range(10) for r in [4 if i % 2 else 9]], INK)
        else:
            for h in (-2, 3):
                self.line([(x+i, y+h+1.6*sin(i*.49)) for i in range(-7, 8)], INK, 2)


def bridge(c, a, b):
    x, y = project(*a[:3])
    u, v = project(*b[:3])
    length = ((u-x)**2 + (v-y)**2)**.5
    # The projected grass ledges are ellipses, so each end meets a different radius.
    span = ((u-x)**2 + ((v-y)/.61)**2)**.5
    start, end = 9.1*a[3]/span, 1-9.1*b[3]/span

    def point(t, lateral, height=0):
        p = start + (end-start)*t
        return (x+(u-x)*p-lateral*(v-y)/length,
                y+(v-y)*p+lateral*(u-x)/length + 20*t*(1-t)-height)

    for side in (-6, 6):
        c.line([point(i/20, side) for i in range(21)], "#66537D", 3)
    count = max(6, int(length*(end-start)/6))
    for i in range(count):
        plank = [point((i+.5)/count, d) for d in (-8, 8)]
        c.line(plank, "#A76654", 6)
        c.line(plank, "#FFE0A1" if i % 2 else "#FCC681", 4)
    for side in (-7, 7):
        c.line([point(i/20, side, 9) for i in range(21)], "#6B5272", 2)
        for i in range(5):
            c.line([point(i/4, side, h) for h in (0, 11)], "#6B5272", 2)


def island(c, name, x, y, r):
    # Faceted cliffs under a grass ledge. Landmark sizes are illustrative.
    bottom = (x-4, y+r*.98)
    rock = [(x+r*i/4, y+r*(.22-.012*i*i)) for i in range(-4, 5)]
    tones = ("#8979B2", "#ADA1D4", "#C1B1D9", "#9184B9",
             "#7C719F", "#695C92", "#5D5185", "#71649A")
    for a, b, color in zip(rock, rock[1:], tones):
        c.poly([a, b, bottom], color)
    c.oval(x, y+7, r, .61*r, "#356F72")
    c.oval(x, y+3, r, .61*r, "#5AB295")
    c.oval(x, y, r, .61*r, "#85D6AA")
    c.oval(x-.1*r, y-.08*r, .88*r, .53*r, "#BEE79F")
    rng = Random(name)
    for _ in range(int(r*.65)):
        a, k = rng.random()*tau, rng.uniform(.32, .91)*r
        sx, sy = x+k*cos(a), y+k*sin(a)*.57
        c.oval(sx, sy, 2.2, 1.5, rng.choice(["#65BC8C", "#FFFFD0", "#F39B7C"]))
    if name == "home":
        for i, tint in enumerate(COLORS.values()):
            u, v = x+(i-2)*15, y-36+(i-2)**2*2
            c.line([(u, v), (u, v-14)], "#655C88", 12)
            c.line([(u, v-3), (u, v-12)], tint, 9)
    elif name == "windmill":
        x, y = x-10, y-8
        c.poly([(x-17, y), (x-9, y-34), (x+9, y-34), (x+17, y)], PAPER)
        c.poly([(x, y), (x+2, y-34), (x+9, y-34), (x+17, y)], "#F1AD71")
        c.poly([(x-16, y-30), (x, y-49), (x+16, y-30)], "#CA604D")
        c.line([(x-6, y), (x-6, y-10)], INK, 6)
        for i in range(4):
            a = tau*i/4+.49
            blade = [(x+w*cos(a)-h*sin(a), y-28+w*sin(a)+h*cos(a))
                     for w, h in [(2, 0), (35, -3), (35, 5), (9, 3)]]
            c.poly(blade, PAPER)
            c.line(blade[:2], "#874955", 2)
        c.oval(x, y-28, 4, 4, "#9B4840")
    elif name in ("temple", "lookout"):
        wide = name == "temple"
        w, h = (35, 38) if wide else (16, 26)
        c.line([(x-w-6, y), (x+w+6, y)], "#847490", 6)
        for dx in range(-w, w+1, w//2):
            c.line([(x+dx, y-2), (x+dx, y-h)], "#CE9F7F", 8)
            c.line([(x+dx-2, y-2), (x+dx-2, y-h)], PAPER, 5)
        c.poly([(x-w-9, y-h), (x, y-h-16), (x+w+9, y-h)],
               "#EB805E" if wide else "#337F81")
        c.line([(x-w-8, y-h), (x+w+8, y-h)], PAPER, 4)
    elif name == "tree":
        c.line([(x+12, y+7), (x+9, y-33)], "#79445E", 10)
        for dx, dy, radius in [(-12, -24, 16), (28, -22, 22), (5, -42, 26)]:
            c.oval(x+dx, y+dy, radius, radius, "#CB5482")
            c.oval(x+dx-3, y+dy-5, radius-1, radius-4, "#FC92A4")
            c.oval(x+dx-6, y+dy-10, radius-8, radius-10, "#FFD1B0")
    elif name == "koi":
        c.oval(x, y, 42, 26, PAPER)
        c.oval(x, y, 40, 24, "#41B8CE")
        c.oval(x-11, y-6, 8, 3, "#FF8D47")
        c.oval(x+17, y+9, 7, 3, "#FFE3A6")
        for i, shade in enumerate(("#4BA3DA", "#ACEAFF", PAPER, "#6DCDEF")):
            c.line([(x+i*5, y+20), (x+i*5+4, y+74-i*4)], shade, 5)
    elif name == "crystal":
        for dx, h in [(-9, 27), (3, 44), (16, 24)]:
            c.poly([(x+dx-9, y-11), (x+dx, y-h), (x+dx+9, y-11), (x+dx, y)], "#7460C7")
            c.poly([(x+dx-9, y-11), (x+dx, y-h), (x+dx, y)], "#B4A5FF")
    elif name == "meadow":
        for dx, dy in [(-23, -5), (-5, 11), (24, 16)]:
            c.line([(x+dx, y+dy), (x+dx, y+dy-9)], "#399D7A", 3)
            c.oval(x+dx, y+dy-10, 6, 5, "#FF866B")
            c.oval(x+dx, y+dy-10, 2, 2, PAPER)


@lru_cache(maxsize=4)
def backdrop(islands, bridges, chimes, pads, family, bonus):
    image = Image.new("RGB", (SIZE[0]*2, SIZE[1]*2), DEEP)
    c = Chart(image, 2)
    sky = ("#14254F", "#584C8D", "#9E88C1") if bonus else ("#68BBDD", "#FEE8C9", "#C9E5F7")
    for i in range(2):
        a, b = (np.array(list(bytes.fromhex(k[1:]))) for k in sky[i:i+2])
        for j in range(320):
            c.line([(0, j+320*i), (792, j+320*i)], tuple((a+(b-a)*j/320).astype(int)), 2)
    rng = Random(42)
    if bonus:
        for i in range(210):
            x, y = rng.randrange(790), rng.randrange(640)
            r = rng.choice((1, 1, 2, 3))
            c.oval(x, y, r, r, rng.choice([PAPER, GOLD, AQUA]))
        island(c, "stars", 394, 324, 134)
        c.poly([(394, 189), (437, 249), (394, 300), (351, 249)], "#FF88A9")
        c.poly([(394, 189), (394, 300), (351, 249)], "#FFC3CE")
        c.text(394, 509, "Star Isle", PAPER, 30, "mm")
    else:
        c.oval(79, 59, 43, 43, "#FFE7A7")
        c.oval(79, 59, 37, 37, "#FFF6CA")
        for x, y, k in [(22, 82, 2), (138, 86, 1), (677, 106, 2), (285, 235, 1),
                        (46, 554, 3), (677, 504, 2), (372, 530, 1), (512, 201, 1)]:
            for dx, dy, w, h in [(0, 0, 46, 5), (-5, -4, 17, 12), (14, -4, 14, 7)]:
                c.oval(x+k*dx, y+k*dy, k*w, k*h, "#FFFDF1")
            c.line([(x+12*k, y+9*k), (x+52*k, y+9*k)], PAPER, 2)
        for x, y in [(201, 56), (627, 132), (292, 45), (595, 150), (711, 61)]:
            c.line([(x-6, y-2), (x, y+1), (x+6, y-2)], "#567C9E", 2)
        coords = {name: data for name, *data in islands}
        for a, b in bridges:
            bridge(c, coords[a], coords[b])
        for name, x, y, z, r in islands:
            u, v = project(x, y, z)
            island(c, name, u, v, r*9.6)
            # Offset captions away from bridge approaches and walkable surfaces.
            dx, dy = {
                "temple": (0, -81), "windmill": (0, 76), "lookout": (0, -64),
                "stepping": (0, -43), "tree": (67, -51), "crystal": (0, 71),
                "koi": (49, 71), "meadow": (0, 79), "home": (0, -75),
            }[name]
            c.text(u+dx, v+dy, name.title(), INK, 17, "mm")
        for x, y, z in pads:
            u, v = project(x, y, z)
            c.oval(u, v, 11, 6, INK)
            c.oval(u, v-2, 10, 5, "#FF7058")
            c.line([(u-4, v-1), (u, v-4), (u+4, v-1)], PAPER, 2)
        for name, _, x, y, z in chimes:
            u, v = project(x, y, z)
            c.line([(u, v), (u, v-14)], INK, 3)
            c.icon(u, v-16, name)
    c.text(816, 40, "Sky Isles", PAPER, 32)
    c.text(816, 81, f"EXAM   0{list(GOALS).index(family)+1}", AQUA, 14)
    c.text(816, 109, GOALS[family], PAPER, 20)
    c.line([(816, 140), (1032, 140)], "#38526B")
    c.text(816, 165, "CHIMES", PALE, 14)
    for i, (name, place, *_) in enumerate(chimes):
        y = 204 + i*44
        c.icon(830, y, name)
        c.text(855, y, name.title(), PAPER, 17)
        c.text(988, y, place.title(), PALE, 14, "rm")
        c.oval(1019, y, 9, 9, "#49667D")
        c.oval(1019, y, 7, 7, DEEP)
    c.line([(816, 410), (1032, 410)], "#38526B")
    c.text(816, 438, "DECISIONS", PALE, 14)
    c.text(816, 508, "Altitude", PALE)
    c.text(816, 543, "Falls", PALE)
    return image.resize(SIZE, Image.Resampling.LANCZOS)


@lru_cache(maxsize=2)
def pilot(gliding):
    image = Image.new("RGBA", (148, 116))
    c = Chart(image, 2)
    u, v = 37, 51
    c.oval(u, v, 15, 5, INK)
    c.oval(u, v, 12, 3, GOLD)
    if gliding:
        for s in (-1, 1):
            c.poly([(u, v-17), (u+34*s, v-25), (u+14*s, v-9)], INK)
            c.poly([(u, v-16), (u+28*s, v-23), (u+13*s, v-11)], PAPER)
    c.oval(u, v-11, 10, 11, INK)
    c.oval(u, v-11, 8, 9, "#E74E38")
    c.oval(u, v-23, 13, 13, INK)
    c.oval(u, v-23, 11, 11, GOLD)
    c.oval(u, v-22, 8, 6, INK)
    for eye in (-3, 3):
        c.oval(u+eye, v-22, 1.5, 2.5, PAPER)
    c.poly([(u-8, v-49), (u+8, v-49), (u, v-39)], "#D83837")
    return image.resize((74, 58), Image.Resampling.LANCZOS)


def draw(obs, family, steps, limit):
    """Return one read-only, history-independent RGB frame per decision."""
    def geometry(records, keys):
        return tuple(tuple(p[k] for k in keys) for p in records)

    islands = geometry(obs["islands"], ("name", "x", "y", "z", "r"))
    bridges = tuple(map(tuple, obs["bridges"]))
    chimes = {p["name"]: p for p in obs["chimes"]}
    order = geometry((chimes[k] for k in obs["mural"]), ("name", "island", "x", "y", "z"))
    pads = geometry(obs["pads"], ("x", "y", "z"))
    image = backdrop(islands, bridges, order, pads, family, obs["bonus"]).copy()
    c = Chart(image, 1)
    progress = obs["progress"]
    c.text(1032, 165, f"{progress} / 5", AQUA, 17, "rm")
    if obs["near"]:
        row = 204 + obs["mural"].index(obs["near"])*44
        c.d.rounded_rectangle((808, row-19, 1038, row+19), 10,
                              outline=COLORS[obs["near"]], width=2)
    for i, (_, _, x, y, z) in enumerate(order[:progress]):
        row = 204 + i*44
        c.oval(1019, row, 10, 10, AQUA)
        c.line([(1014, row), (1018, row+4), (1024, row-4)], INK, 3)
        if not obs["bonus"]:
            u, v = project(x, y, z)
            c.d.ellipse((u-16, v-32, u+16, v), outline=PAPER, width=3)
    if progress == 5 and not obs["bonus"]:
        u, v = project(*obs["portal"])
        c.oval(u, v, 17, 22, PAPER)
        c.oval(u, v, 13, 18, "#765BEB")
        c.oval(u, v, 9, 14, "#CAAEFF")

    x, y, z = obs["position"]
    u, v = (round(394+32*x), round(324+20*z)) if obs["bonus"] else project(x, y, z)
    u, v = max(36, min(756, u)), max(60, min(582, v))
    sprite = pilot(obs["gliding"])
    image.paste(sprite, (u-37, v-51), sprite)

    motion = ("Gliding" if obs["gliding"] else "Airborne" if not obs["grounded"]
              else (obs["island"] or "Bridge").title())
    c.d.rounded_rectangle((222, 589, 566, 626), 18, fill=DEEP)
    c.text(245, 607, motion, AQUA, 17)
    c.text(542, 607, f"X  {x:.1f}     Z  {z:.1f}", PAPER, 16, "rm")
    c.text(1032, 438, f"{steps} / {limit}", PAPER, 18, "rm")
    c.line([(816, 467), (1032, 467)], "#38526B", 6)
    if steps:
        c.line([(816, 467), (816+216*steps/limit, 467)], GOLD, 6)
    c.text(1032, 508, f"{y:.1f}", PAPER, 17, "rm")
    c.text(1032, 543, str(obs["falls"]), PAPER, 17, "rm")
    status, color = "IN PLAY", GOLD
    if obs["status"] == "WIN":
        status, color = "CLEARED", AQUA
    elif steps >= limit:
        status, color = "LIMIT REACHED", "#FFA282"
    elif obs["ring"] == "wrong":
        status, color = "WRONG CHIME", "#FFA282"
    elif obs["ring"] == "correct":
        status, color = "CHIME RUNG", AQUA
    elif obs["open"]:
        status, color = "PORTAL OPEN", "#CCB1FF"
    c.d.rounded_rectangle((816, 578, 1032, 618), 10, fill=color)
    c.text(924, 598, status, DEEP, 17, "mm")
    return np.asarray(image)
