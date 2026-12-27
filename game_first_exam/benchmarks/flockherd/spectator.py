import numpy as np
from PIL import Image, ImageDraw, ImageFont

from metric_rules import TARGETS


def draw(s, family, steps, limit):
    _, line, found, followers, losses = TARGETS[family]
    image = Image.new("RGB", (800, 480), "#122c38")
    p = ImageDraw.Draw(image)
    for j, row in enumerate(s["terrain"]):
        for i, t in enumerate(row):
            x, y = 10 + i*20, 10 + j*20
            p.rectangle((x, y, x+19, y+19), {"#": "#264642", "!": "#b64532", ".": "#81b391"}[t])
            if t == "#":
                p.ellipse((x+3, y+3, x+16, y+16), "#336357")
            if t == "!":
                p.line((x+6, y+6, x+14, y+14), "#ffc68f", 3)
                p.line((x+14, y+6, x+6, y+14), "#ffc68f", 3)
    left, top = s["origin"]
    if line and top <= line <= top+23:
        y = 10+(line-top)*20
        p.line((10, y, 470, y), "#ffdf74", 3)

    def mark(position, color, size, sheep=False):
        x, y = position
        if left <= x < left+23 and top <= y < top+23:
            x, y = 10+round((x-left)*20), 10+round((y-top)*20)
            p.ellipse((x-size, y-size, x+size, y+size), color, "#20354a", 2)
            if sheep:
                p.ellipse((x+2, y-3, x+9, y+3), "#20354a")

    for npc in s["npc"]:
        mark(npc, "#eb7747", 9)
    mark(s["pen"], "#ffdf74", 16)
    for sheep in s["sheep"]:
        mark(sheep, "#fffbed", 9, True)
    mark(s["player"], "#1b58b7", 10)
    labels = ["FLOCK    /    "+family.upper(), f"North to y <= {line}" if line else "Reach the pen",
              f"Found   {s['found']} / {found}", f"Following   {s['following']} / {followers}",
              f"Lost   {s['lost']}   (max {losses})", f"Position   {s['player'][0]} , {s['player'][1]}",
              f"Turns   {steps} / {limit}", s["status"]]
    for i, text in enumerate(labels):
        p.text((493, 38+i*54), text, "#ffdf74" if i in (0, 7) else "#ffffff",
               font=ImageFont.load_default(size=20))
    return np.asarray(image)
