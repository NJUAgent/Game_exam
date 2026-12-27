"""Schematic replay of the area already visible to the player."""
import numpy as np
from PIL import Image, ImageDraw


def draw(state):
    rows = state["grid"]
    image = Image.new("RGB", (704, 640), "#121424")
    pen = ImageDraw.Draw(image)
    size = min(656 // len(rows[0]), 536 // len(rows))
    left = (704 - size*len(rows[0]))//2
    top = (664 - size*len(rows))//2
    colors = {"#": "#40506c", ".": "#929bbb", "<": "#5089c3", ">": "#52d9a4",
              "*": "#f8c45e", "+": "#ae785c", "!": "#e5a366", "M": "#eb526a", "N": "#70c290"}
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            if tile == "?":
                continue
            a, b = left + x*size, top + y*size
            pen.rectangle((a, b, a+size-2, b+size-2), colors[tile])
            if tile in "<>+*!MN":
                pen.text((a+size//2, b+size//2), tile, fill="#101d30", anchor="mm", font_size=max(9, size-2))
    u, v = left + size*state["x"], top + size*state["y"]
    pen.ellipse((u, v, u+size-1, v+size-1), "#fff6ee", "#ab3250", width=2)
    pen.text((20, 14), f"DUNGEON   /   FLOOR {state['depth']}", fill="#f9f7f3", font_size=20)
    pen.text((290, 15), f"HP {state['hp']} / {state['max_hp']}    Turn {state['turns']:g}", fill="#f9f7f3", font_size=18)
    pen.text((677, 15), f"Loot   {state['taken']} / {state['quota']}", fill="#f6d370", anchor="ra", font_size=18)
    pen.text((18, 607), "    ".join(state["pack"][-4:]), fill="#d9c3a7", font_size=14)
    return np.asarray(image)
