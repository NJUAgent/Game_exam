import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    pen.rounded_rectangle((14, 14, 466, 466), 18, "#cfb880")

    def mark(x, y, color, radius):
        x, y = 240+x-s["x"], 240+y-s["y"]
        if 28 < x < 452 and 28 < y < 452:
            pen.ellipse((x-radius, y-radius, x+radius, y+radius), color, "#fff")

    for key in s["blocks"]:
        x, y = map(int, key.split("."))
        mark(x*32, y*32, "#664834", 12)
    for x, y, hp in s["trees"]:
        mark(x, y, "#25735a", 5+hp/11)
    for x, y in s["food"]:
        mark(x, y, "#cf333e", 6)
    mark(s["x"], s["y"], "#192546", 9)
    for i, line in enumerate(["CRAB ISLAND", family.upper(), f"Wood   {s['wood']}",
                              f"Blocks   {len(s['blocks'])}", f"Crabs   {s['crabs']}",
                              f"Health   {s['hp']}", f"Turns   {steps} / {limit}", s["status"]]):
        pen.text((500, 35+i*54), line, "#71e5ce" if i in (0, 7) else "white",
                 font=ImageFont.load_default(size=23))
    return np.asarray(im)
