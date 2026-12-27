"""Render an audit view of the agent's local scan."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(state):
    image = Image.new("RGB", (760, 480), "#071523")
    d = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=22)
    body = ImageFont.load_default(size=16)
    teal, gold, white, red = "#59e8d1", "#ffca79", "#e6f4f6", "#f66d71"
    d.text((24, 14), "404   /   MISSION", teal, font=title)
    d.text((371, 20), f"FRAME   {state['frame']:04d}", white, font=body)
    d.text((534, 20), state["outcome"].upper(), gold, font=body)
    for j, row in enumerate(state["sonar"]):
        for i, tile in enumerate(row):
            x, y = 22 + 26*i, 57 + 26*j
            d.rectangle((x, y, x+24, y+24), fill="#32536b" if tile == "#" else "#0b2335")
            if tile == "X":
                d.ellipse((x+5, y+5, x+19, y+19), fill=red)
                for k in (-1, 1):
                    d.line((x+12-9*k, y+3, x+12+9*k, y+21), fill=red, width=2)
            elif tile == "O":
                d.ellipse((x+4, y+4, x+20, y+20), outline=white, width=2)
            elif tile == "E":
                d.text((x+6, y+3), "E", teal, font=body)
    ox, oy = state["origin"]
    for a, b in state["cards"]:
        if 0 <= a-ox < 19*40 and 0 <= b-oy < 15*40:
            x, y = 22 + (a-ox)*26//40, 57 + (b-oy)*26//40
            d.rounded_rectangle((x+6, y+3, x+18, y+21), radius=3, fill=gold)
    px, py = 34 + (state["x"]-ox)*26//40, 69 + (state["y"]-oy)*26//40
    d.ellipse((px-12, py-8, px+12, py+8), fill=teal)
    d.ellipse((px+1, py-4, px+8, py+3), fill="#071523")
    for i, (label, number) in enumerate([
        ("OXYGEN", state["oxygen"]),
        ("CARDS", f"{state['total'] - len(state['cards'])} / {state['total']}"),
        ("MOVES LEFT", state["moves_left"]),
        ("ENGINE", "ON" if state["boosting"] else "READY" if state["ready"] else "CHARGING"),
        ("CHARGES", state["charges"]),
    ]):
        d.text((540, 69 + 75*i), label, white, font=body)
        d.text((540, 92 + 75*i), str(number), gold if i == 1 else teal, font=title)
    return np.array(image)
