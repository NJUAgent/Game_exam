import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    s = dict(s, width=9, height=9)
    size = min(448 // s["width"], 448 // s["height"])

    def tile(x, y, color, symbol):
        x = 240 + (x - s["width"]/2 + .5)*size
        y = 240 + (y - s["height"]/2 + .5)*size
        r = size*.46
        pen.rounded_rectangle((x-r, y-r, x+r, y+r), size//6, color)
        pen.text((x, y), symbol, "#ffffff", font=ImageFont.load_default(size=size//2), anchor="mm")

    for y in range(s["height"]):
        for x in range(s["width"]):
            tile(x, y, "#28455b", "")
    for x, y in s["walls"]:
        tile(x, y, "#526574", "#")
    for team, color in [("allies", "#138e88"), ("rivals", "#b54365")]:
        for x, y, kind, facing in s[team]:
            tile(x, y, color, str(kind))
    for i, line in enumerate(["13s Tactics", family.upper(), f"Allies  {len(s['allies'])}",
                              f"Rivals  {len(s['rivals'])}", f"Moves  {s['ticks']}",
                              f"Actions  {steps} / {limit}", s["status"]]):
        pen.text((490, 48+i*55), line, "#71e5ce" if i in (0, 6) else "#ffffff",
                 font=ImageFont.load_default(size=24))
    return np.asarray(im)
