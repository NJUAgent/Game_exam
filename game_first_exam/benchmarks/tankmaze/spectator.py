import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#0c1820")
    pen = ImageDraw.Draw(im)
    palette = ["#6befa3", "#ffb14d"]
    for row, tiles in enumerate(s["grid"]):
        for col, cell in enumerate(tiles):
            x, y = 16+27*col, 62+27*row
            if cell == "#":
                pen.rectangle((x, y, x+25, y+25), "#304757", "#80a3af")
            if cell == "*":
                pen.regular_polygon((x+13, y+13, 6), 4, 0, "#ff6469")
    for j, (cx, cy, angle, ready) in enumerate(s["players"]):
        x, y = 16+27*cx, 62+27*cy
        pen.ellipse((x-9, y-9, x+9, y+9), palette[j], "white" if ready else None)
        pen.line((x, y, x+16*math.cos(angle), y+16*math.sin(angle)), palette[j], 4)
    for cx, cy, _, _, owner, *_ in s["projectiles"]:
        x, y = 16+27*cx, 62+27*cy
        pen.ellipse((x-3, y-3, x+3, y+3), palette[owner])
    for j, text in enumerate(["MAZE DUEL", s["maze"], s["mode"], f"Green  {s['points']}",
                              f"Amber  {s['against']}", f"{s['clock']:.1f} s", f"Turn {steps}/{limit}", f"Share  {s['score_share']:.1%}"]):
        pen.text((608, 48+j*50), text, palette[j-3] if j in (3, 4) else "white",
                 font=ImageFont.load_default(size=20))
    return np.asarray(im)
