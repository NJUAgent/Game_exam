import numpy as np
from PIL import Image, ImageDraw, ImageFont
from metric_rules import TARGETS


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    pen.rounded_rectangle((8, 8, 590, 470), 12, "#1c364a")

    def pos(x, y):
        return 20+18*(x-s["west"]), 420-18*(y-s["north"]+20)

    for i, row in enumerate(s["terrain"]):
        for j, tile in enumerate(row):
            x, y = pos(s["west"]+j, s["north"]-i)
            if tile == "#":
                pen.rectangle((x, y-18, x+17, y-1), "#467d8a")
            elif tile == "!":
                pen.polygon([(x, y), (x+9, y-18), (x+17, y)], "#ff775e")
    for x, y, kind in s["clovers"]:
        x, y = pos(x, y)
        if 21 < x < 575 and 35 < y < 425:
            pen.ellipse((x-6, y-6, x+6, y+6), "#eead37" if kind == "Clover4" else "#89ef94")
    _, a, b, h, hooks, frames, reach = TARGETS[family]
    l, y = pos(a, h)
    r, _ = pos(b, h)
    if family != "finish" and 37 < y < 418 and l < 578 and r > 20:
        pen.line((max(20, l), y+8, min(578, r), y+8), "#fff069", 4)
    x, y = pos(s["x"], s["y"])
    if s["anchor"]:
        pen.line((x, y, *pos(*s["anchor"])), "#f6ca92", 3)
    pen.ellipse((x-8, y-8, x+8, y+8), "#ffffff")
    goal = "Clover4" if family == "finish" else f"{a}–{b} / {h}"
    for i, text in enumerate(["SWING A CAT", family.upper(), f"Goal {goal}",
                              f"X {s['x']:.1f} Y {s['y']:.1f}", f"Hooks {s['hooks']} / {hooks}",
                              f"Frames {s['swings']} / {frames}", f"Reach {s['reach']} / {reach}",
                              f"Turn {steps} / {limit}", s["status"]]):
        pen.text((608, 34+48*i), text, "#89ef94" if i in (0, 8) else "white",
                 font=ImageFont.load_default(size=18))
    return np.asarray(im)
