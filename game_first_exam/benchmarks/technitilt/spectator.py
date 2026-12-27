from math import cos, sin
from metric_rules import defeated, score
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#11162c")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((56, 14, 310, 466), 18, "#202747", "#655cd8", 3)
    for x, angle in zip([108, 252], s["flippers"]):
        x = 56 + x*.7
        d.line((x, 386, x+42*cos(angle), 386+42*sin(angle)), "#f496b0", 8)
    for x, y, _, _, role in s["balls"]:
        x, y = 56 + x*.7, 14 + y*.7
        d.ellipse((x-5, y-5, x+5, y+5), "#ffffff" if role == "core" else "#ffbf65")
    for i, line in enumerate(["TECHNICOLOR TILT", family.upper(), s["phase"].upper(),
                              f"Points   {s['points']:,.2f}", f"Boss HP   {s['hp']:.2f}",
                              f"Reserve   {s['coreBalls']}", f"Bosses defeated   {defeated(s)} / 5",
                              f"Actions   {steps} / {limit}", f"Score   {100 * score(s):.2f} / 100"]):
        d.text((370, 36+i*47), line, "#71e5ce" if i in (0, 8) else "white",
               font=ImageFont.load_default(size=22))
    return np.asarray(im)
