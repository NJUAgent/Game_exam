import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#0d2237")
    pen = ImageDraw.Draw(im)
    rows = s["terrain"]
    size = min(530 // len(rows[0]), 420 // len(rows))

    def pos(x, y):
        return (278 + (x - len(rows[0])/2)*size, 240 + (y - len(rows)/2)*size)

    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            color = {"#": "#405667", ".": "#172d41", "+": "#19556a"}[v]
            u, w = pos(x, y)
            pen.rectangle((u, w, u+size-1, w+size-1), color)
    x, y, width, height = s["goal"]
    pen.rectangle((*pos(x, y), *pos(x+width, y+height)), outline="#68f9b9", width=3)
    for x, y, d in s["guards"]:
        u, v = pos(x+.5, y+.5)
        r = size*.42
        pen.ellipse((u-r, v-r, u+r, v+r), "#fa6d63")
        angle = math.radians(d)
        pen.line((u, v, u+2*size*math.cos(angle), v+2*size*math.sin(angle)),
                 fill="#ffe0b8", width=2)
    for i, (x, y) in enumerate(s["players"]):
        u, v = pos(x+.35+.3*i, y+.5)
        r = size*.41
        pen.ellipse((u-r, v-r, u+r, v+r), "#1b91ec", "#f9d86a" if s["active"] == i else "#aecff0", 2)
        pen.text((u, v), str(i), fill="white", font=ImageFont.load_default(size=size*.55), anchor="mm")
    for i, line in enumerate(["404 / Remain hidden", f"Level  {s['level']}",
                              f"Guards  {len(s['guards'])}",
                              f"Player  {s['active']}" if s["status"] == "PLAY" else "",
                              f"Orders  {steps} / {limit}", s["status"]]):
        pen.text((560, 65+i*58), line, "#71e5ce" if i in (0, 5) else "#ffffff",
                 font=ImageFont.load_default(size=21))
    return np.asarray(im)
