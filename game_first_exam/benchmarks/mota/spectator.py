"""Asset-free board schematic for replay inspection."""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = "#101926"
GOLD = "#ffcf74"
WHITE = "#f2f6f7"
MUTED = "#9bafc0"
TEAL = "#54e0cc"


@lru_cache
def font(size):
    return ImageFont.load_default(size=size)


def draw(s):
    im = Image.new("RGB", (672, 448), BASE)
    d = ImageDraw.Draw(im)

    def label(x, y, text, size=15, color=WHITE, anchor="lt"):
        d.text((x, y), str(text), font=font(size), fill=color, anchor=anchor)

    d.rounded_rectangle((436, 16, 656, 432), 12, "#1a2a3d")
    label(456, 36, "MAGIC TOWER   /   50", 15, GOLD)
    label(456, 66, "Floor " + s["floor"][2:], 32)
    h = s["hero"]
    for i, (field, value) in enumerate([("Health", h["hp"]), ("Attack", h["atk"]),
                                      ("Defence", h["def"]), ("Gold", h["money"])]):
        label(456, 124 + i*30, field, 16, MUTED)
        label(634, 124 + i*30, value, 17, WHITE, "rt")
    d.line((456, 250, 634, 250), fill="#37495d")
    label(456, 266, "KEYS", 13, MUTED)
    colors = {"yellow": GOLD, "blue": "#87b4ff", "red": "#ff807f"}
    for j, (name, color) in enumerate(colors.items()):
        label(456+j*61, 292, "K " + str(h["items"].get(name+"Key", 0)), 17, color)
    label(456, 346, "Decision " + str(s["tick"]), 16, MUTED)
    state = s["status"] if not (s["menu"] and s["status"] == "PLAY") else "CHOOSE"
    label(456, 382, state, 22, TEAL if state != "LOSS" else "#ff807f")
    for y, row in enumerate(s["grid"]):
        for x, number in enumerate(row):
            l, t = 16+32*x, 16+32*y
            tile = s["tiles"].get(str(number), {})
            obj, cls = tile.get("id", ""), tile.get("cls", "")
            fill = "#35475b" if "Wall" in obj else "#1c2c40"
            d.rectangle((l, t, l+30, t+30), fill)
            if not obj or "Wall" in obj:
                continue
            if obj in ("upFloor", "downFloor"):
                symbol, color = ("UP" if obj == "upFloor" else "DN"), TEAL
            elif cls.startswith("enemy"):
                symbol, color = str(number), "#ff8f88"
            elif "Door" in obj or "Key" in obj:
                symbol = "D" if "Door" in obj else "K"
                color = next((v for k, v in colors.items() if obj.startswith(k)), WHITE)
            elif cls == "items":
                symbol, color = ("+" if "Potion" in obj else "*"), "#b3f7a0"
            else:
                symbol, color = "?", "#cbb6ff"
            label(l+15, t+15, symbol, 13 if len(symbol) > 1 else 19, color, "mm")
    x, y = 31+h["x"]*32, 31+h["y"]*32
    d.ellipse((x-14, y-14, x+14, y+14), TEAL, outline=WHITE, width=2)
    label(x, y, "@", 18, BASE, "mm")
    return np.asarray(im)
