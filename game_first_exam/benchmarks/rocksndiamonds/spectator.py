"""Spectator view built only from the current engine state."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PALETTE = ["#5de6c5", "#ff826c", "#ffcd62", "#ad9bff", "#70b3ef", "#fa9dc6", "#a5d879", "#ebeeff"]
WHITE = "#ecf4ff"
MUTED = "#89a4c3"


def canvas(title, progress):
    image = Image.new("RGB", (800, 544), "#0b1523")
    d = ImageDraw.Draw(image)
    d.text((22, 16), title, WHITE, font=ImageFont.load_default(size=24))
    d.text((776, 22), progress, PALETTE[0], anchor="ra", font=ImageFont.load_default(size=17))
    return image, d


def draw(obs):
    image, d = canvas("Rocks and Diamonds", f"{obs['status']}    /    GEMS LEFT  {obs['needed']}    /    STEP  {obs['tick']}")
    width = obs["width"]
    for i, tile in enumerate(obs["tiles"]):
        x, y = 29 + 19 * (i % width), 89 + 19 * (i // width)
        if tile in (1, 13, 105):
            color = {1: "#67493d", 13: "#66778f", 105: "#33495e"}[tile]
            d.rectangle((x-9, y-9, x+8, y+8), color)
        elif tile == 106:
            d.ellipse((x-8, y-8, x+8, y+8), fill=MUTED, outline=WHITE)
        elif tile == 56:
            d.polygon([(x-8, y), (x, y-8), (x+8, y), (x, y+8)], PALETTE[0])
        elif tile in (78, 79):
            d.ellipse((x-8, y-8, x+8, y+8), fill=PALETTE[3 if tile == 78 else 1])
            d.text((x, y), "B" if tile == 78 else "F", fill="#101620", anchor="mm")
        elif tile in (7, 107):
            d.rectangle((x-8, y-8, x+8, y+8), outline=PALETTE[0 if tile == 107 else 2], width=3)
        elif tile:
            d.rectangle((x-9, y-9, x+8, y+8), outline=PALETTE[1], width=3)
    x, y = 29 + 19 * obs["player"][0], 89 + 19 * obs["player"][1]
    d.ellipse((x-9, y-9, x+9, y+9), fill=PALETTE[2], outline=WHITE, width=2)
    return np.asarray(image)
