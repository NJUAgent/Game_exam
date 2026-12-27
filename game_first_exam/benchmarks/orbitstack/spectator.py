import numpy as np
from PIL import Image, ImageDraw, ImageFont

from metric_rules import TARGETS


def draw(s, family, steps, limit):
    image = Image.new("RGB", (800, 480), "#0e1b30")
    pen = ImageDraw.Draw(image)
    scale = 216 / s["rim"]

    def circle(r, fill, border):
        r *= scale
        pen.ellipse((240-r, 240-r, 240+r, 240+r), fill, border, 2)

    def label(x, y, text, size, color="#e5edf6"):
        pen.text((x, y), text, color, font=ImageFont.load_default(size=size))

    circle(s["rim"], "#142942", "#6285a7")
    for polygon in s["supports"]:
        pen.polygon([(240+x*scale, 240+y*scale) for x, y in polygon], "#607893", "#a9c4da")
    circle(s["core"], "#a43652", "#fa8791")
    for idx, polygon in enumerate(s["blocks"]):
        fill = "#ffd181" if idx == s["placed"]-1 else "#5ce0bd"
        pen.polygon([(240+x*scale, 240+y*scale) for x, y in polygon], fill, "#17354c", 2)

    label(484, 41, "CELESTIAL LIGHTHOUSE", 21, "#5ce0bd")
    label(484, 93, f"LEVEL  {TARGETS[family][0]} / 12", 23)
    label(484, 145, f"Placed    {s['placed']} / {s['total']}", 20)
    label(484, 190, f"Current   {s['current'] or '-'}", 20)
    label(484, 230, f"Next        {s['next'] or '-'}", 20)
    label(484, 270, f"Turn        {s['turn_angle']} degrees", 20)
    label(484, 312, f"Steps      {steps} / {limit}", 20)
    label(484, 390, s["status"], 26, "#fa8791" if s["result"] < 0 else "#5ce0bd")
    return np.asarray(image)
