import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#0d2237")
    pen = ImageDraw.Draw(im)
    rows = s["terrain"]
    size = min(530 // len(rows[0]), 420 // len(rows))

    def tile(x, y, color, symbol=""):
        x = 278 + (x - len(rows[0])/2 + .5)*size
        y = 240 + (y - len(rows)/2 + .5)*size
        r = size*.46
        pen.rounded_rectangle((x-r, y-r, x+r, y+r), size//6, color)
        pen.text((x, y), symbol, "#ffffff", font=ImageFont.load_default(size=size//2), anchor="mm")

    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if v in "1234":
                tile(x, y, "#436a78")
            elif v == "5":
                tile(x, y, "#21a38e" if not s["grow"] + s["shrink"] else "#754fae", "O")
            elif v == "6":
                tile(x, y, "#dc3d48", "^")
            else:
                tile(x, y, "#142c43")
    for k, color, sign in [("grow", "#22a678", "+"), ("shrink", "#b14670", "-")]:
        for x, y in s[k]:
            tile(x, y, color, sign)
    for j, (x, y) in enumerate(s["body"]):
        tile(x, y, "#fb9748" if j else "#ff6c44", "" if j else "o.o")
    for i, line in enumerate(["Non-Mewtonian Cat", f"Board  {s['level']}",
                              f"Grow  {len(s['grow'])}", f"Shrink  {len(s['shrink'])}",
                              f"Moves  {steps} / {limit}", s["status"]]):
        pen.text((560, 65+i*58), line, "#71e5ce" if i in (0, 5) else "#ffffff",
                 font=ImageFont.load_default(size=21))
    return np.asarray(im)
