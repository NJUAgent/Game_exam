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



def render(obs, metrics, done):
    outcome = "WIN" if metrics["win"] == 1 else "LOSS" if done else "LIVE"
    if "match_number" in obs:
        outcome = f"MATCH  {obs['match_number']}    /    SCORE  {metrics['win']:.0%}"
    image, d = canvas("Orbit Wars", f"{outcome}    /    TURN  {metrics['tick']:03}")
    for i, score in enumerate(metrics["scores"]):
        label = "YOU" if i == 0 else f"BOT  {i}"
        y = 88 + i * 106
        d.rounded_rectangle((524, y, 774, y + 90), 12, "#172739")
        d.text((545, y + 12), label, PALETTE[i], font=ImageFont.load_default(size=18))
        d.text((545, y + 40), str(score), WHITE, font=ImageFont.load_default(size=28))

    d.ellipse((207, 246, 299, 338), fill="#ffc252", outline="#925831", width=5)
    for _, owner, x, y, radius, ships, _ in obs["planets"]:
        x, y, r = 23 + 4.6 * x, 62 + 4.6 * y, radius * 4.6
        color = PALETTE[owner] if owner >= 0 else MUTED
        d.ellipse((x-r, y-r, x+r, y+r), fill="#233747", outline=color, width=2)
        d.text((x, y), str(ships), WHITE, anchor="mm")
    for _, owner, x, y, _, _, _ in obs["fleets"]:
        x, y = 23 + 4.6 * x, 62 + 4.6 * y
        d.ellipse((x-3, y-3, x+3, y+3), fill=PALETTE[owner])
    return np.asarray(image)
