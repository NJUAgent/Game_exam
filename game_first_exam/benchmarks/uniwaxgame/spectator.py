from math import cos, sin, pi
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    size = min(540 / (s["width"] + s["height"]/2), 440 / s["height"])
    tiles = {p: ("", "#4d5562") for p in s["blocked"]}
    for p, ttl in s["temporary"]:
        tiles[p] = (str(ttl), "#805663")
    for group, symbol, color in [(s["seals"], "S", "#a07652"), (s["gems"], "*", "#188896"),
                                 ([s["key"]], "K", "#c89110"), ([s["player"]], "P", "#009970"),
                                 ([s["shadow"]], "X", "#a42f69")]:
        for pos in group:
            if pos:
                tiles[f"{pos['q']},{pos['r']}"] = (symbol, color)
    for r in range(s["height"]):
        for q in range(s["width"]):
            x = 25 + (q + r/2 + .55)*size
            y = 240 + (r - (s["height"]-1)/2)*size*.866
            letter, color = tiles.get(f"{q},{r}", ("", "#265277"))
            pen.polygon([(x+size*.54*sin(i*pi/3), y+size*.54*cos(i*pi/3))
                         for i in range(6)], color)
            pen.text((x, y), letter, "white", font=ImageFont.load_default(size=20), anchor="mm")
    owner = "P" if s["hasKey"] else ("X" if s["enemyKey"] else "-")
    for i, line in enumerate(["UNIWAX", family.upper(), f"Island {s['level']}",
                              f"Turn {steps}/{limit}", f"Key  {owner}", s["status"]]):
        pen.text((580, 55+i*60), line, "#71e5ce" if i in (0, 5) else "white",
                 font=ImageFont.load_default(size=24))
    return np.asarray(im)
