import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    s = dict(s, width=6, height=6)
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
    for x, y, element, pattern in s["pickups"]:
        tile(x, y, ["#af452a", "#255ab2", "#26814b"][element], "o+x-|"[pattern])
    for x, y, health, charge in s["enemies"]:
        tile(x, y, "#812745", str(health))
    tile(*s["player"], "#7963cd", "P")
    for i, line in enumerate(["RUNEKEEPER", family.upper(), f"Score  {s['score']}",
                              f"Health  {s['health']}", f"Turns  {steps} / {limit}", s["status"]]):
        pen.text((490, 48+i*62), line, "#71e5ce" if i in (0, 5) else "#ffffff",
                 font=ImageFont.load_default(size=25))
    return np.asarray(im)
