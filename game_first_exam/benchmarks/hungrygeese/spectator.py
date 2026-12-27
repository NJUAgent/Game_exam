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



def render(obs, wins, scores):
    label = f"{obs['tier']}    Match {obs['match']}/20    Turn {obs['step']}/199    {wins} wins"
    image, d = canvas("Hungry Geese", label)
    for i, score in enumerate(scores):
        label = "YOU" if i == 0 else f"BOT  {i}"
        y = 88 + i * 106
        d.rounded_rectangle((524, y, 774, y + 90), 12, "#172739")
        d.text((545, y + 12), label, PALETTE[i], font=ImageFont.load_default(size=18))
        d.text((545, y + 40), str(score), WHITE, font=ImageFont.load_default(size=28))

    for pos in range(77):
        x, y = 42 + 43 * (pos % 11), 163 + 43 * (pos // 11)
        d.rounded_rectangle((x-20, y-20, x+20, y+20), 6, "#18283a")
        if pos in obs["food"]:
            d.ellipse((x-8, y-8, x+8, y+8), fill=WHITE)
        for i, body in enumerate(obs["geese"]):
            if pos in body:
                d.rounded_rectangle((x-18, y-18, x+18, y+18), 12, PALETTE[i])
                if pos == body[0]:
                    d.text((x, y), str(i), "#102134", anchor="mm", font=ImageFont.load_default(size=22))
    return np.asarray(image)
