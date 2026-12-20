import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#101733")
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=20)
    for i in range(90):
        x, y = (i*139 - steps*8) % 800, 45 + i*i*31 % 242
        d.ellipse((x, y, x+2, y+2), "#5b7090")
    for y in (86, 163, 240):
        d.line((0, y, 800, y), fill="#263353")
    for obj, x, y in s["objects"]:
        if obj == "rock":
            d.ellipse((x-21, y-21, x+21, y+21), "#b4725a", "#f7ba86", 3)
        else:
            d.polygon([(x-12, y), (x, y-14), (x+12, y), (x, y+14)], "#4ff0d6")
    x, y = s["ship"]
    d.polygon([(x-21, y-17), (x+25, y), (x-21, y+17), (x-11, y)], "#ffe277")
    d.text((25, 16), f"{family.upper()}    {steps}/{limit}    {s['status']}", "white", font=font)
    d.text((25, 304), f"Shield  {s['shield']}      Minerals  {s['minerals']}      Energy  {s['energy']}",
           "#b8dafa", font=font)
    for i, card in enumerate(s["hand"]):
        x = i*250 + 36
        d.rounded_rectangle((x, 359, x+226, 450), 14, "#263353")
        d.text((x+113, 405), f"{i+1}   {card or '-'}", "#ffffff", font=font, anchor="mm")
    return np.asarray(im)
