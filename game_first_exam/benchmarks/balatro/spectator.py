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
    deck = obs["deck"].title()
    image, d = canvas(f"Balatro    /    {deck} deck", obs["state"].replace("_", " "))
    info = obs["round"]
    d.text((34, 94), f"{info['chips']}  /  {obs['target']} chips", WHITE, font=ImageFont.load_default(size=40))
    d.text((34, 158), f"Hands left   {info['hands_left']}      Discards   {info['discards_left']}", MUTED,
           font=ImageFont.load_default(size=22))
    for i, card in enumerate(obs["cards"]):
        suit, rank = card.split("_")
        x = 29 + i * 94
        d.rounded_rectangle((x, 239, x+82, 377), 10, WHITE)
        ink = "#ce4853" if suit in "HD" else "#1c2b40"
        d.text((x+41, 287), rank, ink, anchor="mm", font=ImageFont.load_default(size=36))
        d.text((x+41, 335), suit, ink, anchor="mm", font=ImageFont.load_default(size=23))
    d.text((34, 412), f"Blinds cleared    {len(obs['cleared'])}/{obs['goal']}      Cash   ${obs['money']}",
           PALETTE[0], font=ImageFont.load_default(size=23))
    d.text((34, 510), f"{obs['stake']}    Hands played {obs['plays']}", MUTED,
           font=ImageFont.load_default(size=16))
    names = "  /  ".join(c["label"] for c in obs["jokers"]["cards"])
    d.text((34, 471), names[:78], WHITE, font=ImageFont.load_default(size=16))
    return np.asarray(image)
