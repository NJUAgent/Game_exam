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



def render(obs, score):
    label = f"Match {obs['match']}/12    Turn {obs['step']}/120    Target {obs['target']}    {100 * score:.2f} pts"
    image, d = canvas(f"Halite   L{obs['tier']}", label)
    for i, (score, _, _) in enumerate(obs["players"]):
        label = "YOU" if i == 0 else f"BOT  {i}"
        y = 88 + i * 106
        d.rounded_rectangle((524, y, 774, y + 90), 12, "#172739")
        d.text((545, y + 12), label, PALETTE[i], font=ImageFont.load_default(size=18))
        d.text((545, y + 40), str(score), WHITE, font=ImageFont.load_default(size=28))

    def center(i):
        return 39 + 22 * (i % 21), 74 + 22 * (i // 21)

    for i, amount in enumerate(obs["halite"]):
        x, y = center(i)
        r = min(9, int(amount ** 0.5 / 2))
        d.rectangle((x-10, y-10, x+10, y+10), "#18273b")
        if r:
            d.ellipse((x-r, y-r, x+r, y+r), fill="#947443")
    for i, (_, yards, ships) in enumerate(obs["players"]):
        for pos in yards.values():
            x, y = center(pos)
            d.rectangle((x-10, y-10, x+10, y+10), outline=PALETTE[i], width=3)
        for pos, cargo in ships.values():
            x, y = center(pos)
            d.polygon([(x, y-8), (x+8, y+7), (x-8, y+7)], PALETTE[i])
            if cargo:
                d.point((x, y+2), WHITE)
    return np.asarray(image)
