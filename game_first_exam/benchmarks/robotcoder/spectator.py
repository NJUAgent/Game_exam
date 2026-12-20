from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont


@lru_cache(maxsize=24)
def font(size):
    return ImageFont.load_default(size=size)


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    width, height = len(s["grid"][0]), len(s["grid"])
    size = min(448 // width, 448 // height)

    def tile(x, y, color, symbol):
        x = 240 + (x - width/2 + .5)*size
        y = 240 + (y - height/2 + .5)*size
        r = size*.46
        pen.rounded_rectangle((x-r, y-r, x+r, y+r), size//6, color)
        pen.text((x, y), symbol, "#ffffff", font=font(size//2), anchor="mm")

    for y, row in enumerate(s["grid"]):
        for x, letter in enumerate(row):
            color = {"_": "#28455b", "F": "#516983", "G": "#159387"}.get(
                letter, "#b36b16" if letter.islower() else "#784ab2")
            tile(x, y, color, "" if letter in "_F" else letter)
    dock = s["dock"]
    if dock and dock[:2] != s["robot"][:2] and s["grid"][dock[1]][dock[0]] == "_":
        tile(dock[0], dock[1], "#287040", "^>v<"[dock[2]])
    x, y, direction = s["robot"]
    tile(x, y, "#101c28", "^>v<"[direction])
    state = "PASS" if s["won"] else ("FAIL" if s["done"] or steps == limit else "EDIT")
    code = s["program"]
    caps = s["limits"]
    loops = sum(c.isdigit() for c in code)
    lines = ["Robot Coder", f"{family.upper()}   /   {state}",
             f"Map {s['level']}    Cleared {s['cleared']} / {s['maps']}",
             f"Actions {steps} / {limit}    Loops {loops} / {caps['loops']}",
             f"Code {len(code)} / {caps['length']}    Ticks {s['executed']} / {caps['ticks']}"]
    for i, line in enumerate(lines):
        pen.text((480, 14+i*34), line, "#71e5ce" if i < 2 else "#ffffff",
                 font=font(27 if not i else 18))
    leg = f"Return to {dock}" if dock else "Deliver all parcels"
    pen.text((480, 181), leg, "#98e8ab", font=font(17))
    for i, token in enumerate(code):
        x, y = i % 21, i // 21
        pen.text((485+x*15, 215+y*23), token, "#ffcb81" if token in "23456789)" else "#ffffff",
                 font=font(19), anchor="mm")
    return np.asarray(im)
