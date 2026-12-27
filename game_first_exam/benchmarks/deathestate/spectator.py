import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#191b2b")
    pen = ImageDraw.Draw(im)

    def tile(x, y, cell):
        color = {".": "#34304a", "H": "#e99e52", "R": "#7588a7", "!": "#ce475c"}[cell]
        pen.rounded_rectangle((x, y, x+26, y+26), radius=4, fill=color)
        if cell == "H":
            pen.polygon([(x+5,y+12), (x+13,y+5), (x+21,y+12)], fill="#793f3b")
            pen.rectangle((x+8,y+12,x+18,y+20), "#fff2cf")
            pen.rectangle((x+12,y+15,x+15,y+20), "#8d4b39")

    for y, row in enumerate(s["terrain"]):
        for x, v in enumerate(row):
            tile(24 + x*29, 24 + y*29, v)
    for y, row in enumerate(s["request"]):
        for x, v in enumerate(row):
            tile(500 + x*29, 267 + y*29, v)
    lines = ["Death Estate", f'Challenge {s["level"]}   /   {s["phase"].upper()}',
             f'Occupied   {s["covered"]} / {s["target"]}', f'Skips left   {s["skips"]}',
             f'Decisions   {steps} / {limit}']
    for i, line in enumerate(lines):
        pen.text((500, 34+i*45), line, "#ffb466" if i == 0 else "#ffffff",
                 font=ImageFont.load_default(size=30 if not i else 21))
    pen.text((500, 393), s["status"], "#9ee8ce", font=ImageFont.load_default(size=26))
    return np.asarray(im)
