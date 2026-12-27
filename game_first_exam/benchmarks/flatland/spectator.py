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


def draw(edges, obs, metrics):
    tick = obs["tick"]
    image, d = canvas("Flatland", f"ARRIVED  {sum(metrics['arrivals'])} / {len(metrics['arrivals'])}    ·    TICK  {tick}")

    def center(point):
        return 34 + point[1] * 15, 64 + point[0] * 15

    for edge in edges:
        d.line((center(edge), center(edge[4:])), "#506781", 4)
    for i, train in enumerate(obs["trains"]):
        x, y = center(train["goal"])
        d.rectangle((x-7, y-7, x+7, y+7), outline=PALETTE[i % len(PALETTE)], width=2)
        if train["position"]:
            x, y = center(train["position"])
            d.ellipse((x-6, y-6, x+6, y+6), fill=PALETTE[i % len(PALETTE)], outline=WHITE)
        if len(obs["trains"]) <= 8:
            pos, label, size = (534, 87 + 51*i), train["state"], 16
        else:
            rows = max(16, (len(obs["trains"]) + 1) // 2)
            pos = (520 + (i//rows)*140, 76 + (i%rows)*(448//rows))
            label, size = train["state"].replace("READY_TO_DEPART", "READY"), 12
        d.text(pos, f"{i+1:02}  {label}", PALETTE[i % len(PALETTE)], font=ImageFont.load_default(size=size))
    return np.asarray(image)
