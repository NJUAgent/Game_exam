import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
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
    for t, x, y in s["items"]:
        if t != 4 or s["keys"] < s["locks"]:
            tile(x, y, ["#516983", "#cf9006", "#d34253", "#159387", "#784ab2", "#995933"][t],
                 " o^K#X"[t])
    for (x, y, dead), c, name in zip(s["cats"], ("#080917", "#e7aa19"), "BY"):
        tile(x, y, c, "!" if dead else name)
    for i, line in enumerate(["Roni and Kira", family.upper(), f"Level {s['level']}",
                              f"Coins  {s['coins']} / {s['total']}", f"Keys   {s['keys']} / {s['locks']}",
                              f"Swipes  {steps} / {limit}", s["status"]]):
        pen.text((490, 48+i*55), line, "#71e5ce" if i in (0, 6) else "#ffffff",
                 font=ImageFont.load_default(size=28 if not i else 22))
    return np.asarray(im)
