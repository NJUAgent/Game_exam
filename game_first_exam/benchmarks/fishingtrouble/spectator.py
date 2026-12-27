"""Original cutaway view of the water column and native fishing telemetry."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, SEA = 896, 576, 592
NAVY, DEEP, BLUE = "#0b2336", "#11354b", "#22556d"
PAPER, MIST, TEAL, SUN, RED = "#fff3d9", "#9ec7d1", "#55ebc9", "#ffca63", "#ff7353"
COLORS = {"Basic": SUN, "Basic2": RED, "Eel": "#93ed99", "Jelly": "#eb93ee",
          "Biggo": "#ab98fd", "Cthulhu": "#9aefda"}


@lru_cache(maxsize=18)
def font(size):
    return ImageFont.load_default(size=size)


def label(d, x, y, value, size=16, color=PAPER, anchor="lm"):
    d.text((x, y), str(value), font=font(size), fill=color, anchor=anchor)


@lru_cache(maxsize=1)
def ocean():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    for start, end, a, b in [
        (0, 175, (245, 131, 101), (255, 225, 145)),
        (175, 400, (31, 163, 168), (16, 98, 140)),
        (400, 920, (16, 98, 140), (6, 38, 74)),
    ]:
        for y in range(start, min(H, end)):
            mix = (y-start)/(end-start)
            d.line((0, y, SEA, y), tuple(round(x+(z-x)*mix) for x, z in zip(a, b)))
    d.ellipse((76, 39, 198, 161), "#fff1b5")
    for x, y, w in [(14, 61, 122), (168, 82, 78), (380, 54, 123)]:
        d.polygon([(x, y), (x+.35*w, y-7), (x+.65*w, y-5), (x+w, y+3), (x-16, y+3)], "#ffdaa1")
    for x, high, wide in [(10, 119, 146), (514, 104, 187), (590, 81, 159)]:
        d.polygon([(x-wide, 175), (x, high), (x+wide, 175)], "#b78277")
        d.polygon([(x-wide, 175), (x, high), (x-.27*wide, 151), (x-.21*wide, 158),
                   (x-.35*wide, 175)], "#905e6e")
    for x, y in [(237, 62), (216, 81), (259, 74), (463, 98)]:
        d.line([(x-7, y-2), (x, y+1), (x+7, y-4)], NAVY, 2)
    return img


def fish(d, x, y, species, size=1, facing=1):
    color = COLORS[species]
    r = size * ({"Basic": 14, "Basic2": 21, "Eel": 25}.get(species, 18))
    h = r*(.22 if species == "Eel" else .56)

    def poly(fill, *points):
        d.polygon([(x+u*r*facing, y+v*h) for u, v in points], fill)

    poly(color, (-.58, .1), (-1.52, -1.08), (-1.4, 0), (-1.52, 1.05))
    poly(color, (-.46, -.52), (-.66, -1.42), (.52, -.58))
    d.ellipse((x-r, y-h, x+r, y+h), color)
    poly(PAPER, (-.68, .4), (0, .7), (.94, .21), (.51, .83), (0, 1))
    poly(NAVY, (.05, -.06), (-.53, -.22), (-.24, .42))
    u = x+facing*r*.55
    d.ellipse((u-2, y-4, u+2, y), NAVY)


def boat(d, y):
    d.line([(258, y-43), (348, y-76), (366, y-60)], NAVY, 4)
    d.rounded_rectangle((242, y-50, 273, y-15), 11, RED)
    d.ellipse((248, y-68, 271, y-46), "#d98655")
    d.line([(259, y-43), (281, y-49)], SUN, 7)
    d.pieslice((242, y-76, 275, y-47), 180, 360, NAVY)
    d.rectangle((244, y-63, 281, y-58), NAVY)
    d.ellipse((263, y-56, 266, y-53), NAVY)
    d.polygon([(199, y-27), (347, y-27), (321, y+4), (227, y+4)], NAVY)
    d.polygon([(211, y-18), (334, y-18), (322, y-4), (226, y-4)], RED)
    d.line((199, y-27, 347, y-27), PAPER, 6)
    d.ellipse((286, y-23, 308, y-1), PAPER)
    d.ellipse((292, y-17, 302, y-7), RED)


def scene(img, o):
    t = o["ticks"]
    camera = max(0, round(o["y"]-112))
    surface = 175-camera
    if camera:
        # Water deepens continuously as the view follows the hook.
        d = ImageDraw.Draw(img)
        for y in range(max(surface, 0), H):
            z = max(0, y-surface)
            u = min(1, z/420)
            v = min(1, z/2000)
            d.line((0, y, SEA, y), (round(30-20*u), round(168-65*u-64*v), round(170-36*u-46*v)))
        if surface > 0:
            img.paste(ocean().crop((0, camera, SEA, 175)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(-40, SEA, 135):
        d.polygon([(x, max(0, surface)), (x+67, max(0, surface)),
                   (x+203, H), (x+178, H)], (139, 253, 219, 12))
    for i in range(60):
        x, y = (113*i+int(8*sin(i+t/36))) % SEA, (73*i - camera-t//3) % H
        if y > surface+8:
            r = 1+i % 4
            d.ellipse((x-r, y-r, x+r, y+r), outline=(175, 250, 253, 96))
    for sign in (-1, 1):
        x = 0 if sign == 1 else SEA
        for i in range(9):
            y = (84*i-camera) % 680
            if y > surface+100:
                d.polygon([(x, y), (x+sign*(34+i*5 % 25), y+42), (x, y+180)], (7, 48, 79, 150))
                for j in range(3):
                    p = x+sign*(j*9+4)
                    bend = 7*sin(.035*t+i+j)
                    d.line([(p, y+31), (p+sign*7, y+15), (p+bend, y-7-6*j)], "#19787d", 5)
    d = ImageDraw.Draw(img)
    if surface > -10:
        for x in range(-4, SEA, 24):
            y = round(surface+2*sin(x*.06+t*.08))
            d.arc((x, y-6, x+27, y+6), 0, 180, PAPER, 2)
        boat(d, surface+round(2*sin(t*.045)))
    for z in range(200, 13500, 200):
        y = surface+z
        if 10 < y < H-10 and o["phase"] == "dive":
            d.line((SEA-38, y, SEA-18, y), MIST, 1)
            label(d, SEA-46, y, z, 13, MIST, "rm")
    for species, x, y in o["fish"]:
        fish(d, 56+x*1.2, surface+y, species, facing=1 if x < 205 else -1)
    for x, y in o["mines"]:
        u, v = 56+x*1.2, surface+y
        d.ellipse((u-15, v-15, u+15, v+15), NAVY, RED, 3)
        label(d, u, v, "!", 20, RED, "mm")
    x, y = 56+o["x"]*1.2, surface+o["y"]
    d.line([(366, surface-60), (x, y)], PAPER, 2)
    if o["phase"] == "dive":
        r = o["radius"]
        d.ellipse((x-r*1.2, y-r, x+r*1.2, y+r), outline=SUN if o["boost_time"] else TEAL, width=2)
        for i, name in enumerate(o["load"]):
            a = i*2.4+t*.009
            fish(d, x+cos(a)*(20+i), y+sin(a)*(16+i)+8, name, .75)
    d.arc((x-8, y+1, x+8, y+19), 0, 180, PAPER, 4)
    d.line((x-7, y+10, x-7, y, x, y), PAPER, 3)
    d.ellipse((x-5, y-5, x+5, y+5), RED, PAPER, 2)


def controls(d, o):
    phase = o["phase"]
    if phase == "cast":
        x, y = SEA//2, 349
        d.ellipse((x-110, y-110, x+110, y+110), NAVY)
        d.arc((x-93, y-93, x+93, y+93), 0, 360, BLUE, 9)
        d.arc((x-93, y-93, x+93, y+93), 225, 315, TEAL, 12)
        a = o["angle"]
        d.line((x, y, x+84*cos(a), y+84*sin(a)), SUN, 6)
        d.ellipse((x-10, y-10, x+10, y+10), SUN)
        label(d, x, y+46, f"BOOST   {o['boost']} / 5", 17, PAPER, "mm")
        label(d, x, y+139, "READY" if o["ready"] else "CAST", 21, TEAL if o["ready"] else PAPER, "mm")
    if phase == "arrows":
        d.rounded_rectangle((35, 236, 556, 474), 20, NAVY)
        species, arrows = o["arrows"][0]
        fish(d, 90, 278, species, 1.35)
        label(d, 136, 277, species.upper(), 22)
        label(d, 523, 277, f"{len(o['arrows'])} LEFT", 17, MIST, "rm")
        for i, key in enumerate(arrows[:10]):
            x = 83+47*i
            d.rounded_rectangle((x-20, 320, x+20, 370), 8, SUN if i == 0 else BLUE)
            a = ["right", "down", "left", "up"].index(key)*pi/2
            points = [(x+u*cos(a)-v*sin(a), 345+u*sin(a)+v*cos(a))
                      for u, v in [(-12, -4), (0, -4), (0, -12), (13, 0), (0, 12), (0, 4), (-12, 4)]]
            d.polygon(points, NAVY if i == 0 else PAPER)
        label(d, 66, 409, f"STREAK   {o['combo']}", 17, TEAL)
        label(d, 522, 409, f"{o['time']:.1f} s", 17, SUN, "rm")
        d.rectangle((66, 434, 523, 441), BLUE)
        d.rectangle((66, 434, 66+457*o["time"]/8.4, 441), SUN)
    if phase == "shop":
        d.rounded_rectangle((55, 194, 537, 548), 20, NAVY)
        label(d, 83, 226, "TACKLE SHOP", 22)
        label(d, 505, 226, f"{o['gold']} GOLD", 18, SUN, "rm")
        shop = o["shop"]
        for i, (name, level, cost) in enumerate(shop["offers"]):
            y = 274+35*i
            active = name == shop["selected"]
            d.rounded_rectangle((80, y-15, 512, y+15), 6, TEAL if active else BLUE)
            label(d, 97, y, f"{name.title()}   Lv {level}", 16, NAVY if active else PAPER)
            label(d, 494, y, cost, 16, NAVY if active else SUN if cost <= o["gold"] else MIST, "rm")
        for x, key, text in [(80, "debt", "PAY DEBT"), (300, "fish", "GO FISH")]:
            active = key == shop["selected"]
            d.rounded_rectangle((x, 486, x+210, 526), 7, SUN if active else DEEP)
            label(d, x+105, 506, text, 16, NAVY if active else PAPER, "mm")


def draw(o, family, steps, limit):
    img = ocean().copy()
    scene(img, o)
    d = ImageDraw.Draw(img)
    controls(d, o)
    d.rectangle((SEA, 0, W, H), NAVY)
    d.rectangle((SEA, 0, W, 5), TEAL)
    x, right = SEA+22, W-22
    label(d, x, 38, "Fishing Trouble", 29)
    label(d, x, 72, family.upper(), 16, TEAL)
    status = o["status"]
    if status == "PLAY":
        status = "LIMIT" if steps == limit else o["phase"].upper()
    label(d, right, 72, status, 17, RED if status in ("LOSS", "LIMIT") else SUN, "rm")
    day = o["days"]+int(o["phase"] != "shop")
    label(d, x, 114, f"DAY  {day} / {o['target']['days']}", 16)
    label(d, right, 114, f"STEP   {steps} / {limit}", 15, MIST, "rm")
    d.rounded_rectangle((x, 139, right, 225), 12, DEEP)
    for i, (key, name, color) in enumerate([("gold", "CASH", SUN), ("caught", "LANDED", TEAL), ("best", "STREAK", PAPER)]):
        cx = x+43+86*i
        label(d, cx, 164, name, 13, MIST, "mm")
        label(d, cx, 196, o[key], 24, color, "mm")
    if o["phase"] == "dive":
        label(d, x, 253, f"DEPTH  {o['y']:.0f}", 15)
        time = o["boost_time"] or o["time"]
        label(d, right, 253, f"{'BOOST' if o['boost_time'] else 'DIVE'}   {time:.1f} s", 15, SUN, "rm")
        label(d, x, 284, f"Load   {o['weight']:g} / {o['capacity']:g}", 16, TEAL)
        d.rectangle((x, 305, right, 311), BLUE)
        d.rectangle((x, 305, x+(right-x)*min(o["weight"]/o["capacity"], 1), 311), TEAL)
    else:
        label(d, x, 256, f"EARNED   {o['earned']}", 16, SUN)
        label(d, right, 256, f"MISSED   {o['missed']}", 15, MIST, "rm")
        label(d, x, 295, f"Line {o['line']}     Pole {o['pole']}     Sinker {o['sinker']}", 16)
    d.line((x, 331, right, 331), BLUE, 2)
    label(d, x, 358, f"SCORE    {100*o['score']:.1f} / 100", 15, MIST)
    for i, (k, threshold) in enumerate((k, v) for k, v in o["target"].items() if k != "days"):
        value = o[k]
        passed = value >= threshold
        y = 391+30*i
        d.ellipse((x, y-4, x+8, y+4), TEAL if passed else BLUE)
        label(d, x+18, y, k.title(), 16)
        label(d, right, y, f"{value} / {threshold}", 16, TEAL if passed else PAPER, "rm")
    return np.asarray(img)
