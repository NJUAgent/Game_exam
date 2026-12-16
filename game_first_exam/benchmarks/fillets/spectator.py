"""Diagram of the live native collision cells and fish orientation."""
import numpy as np
from PIL import Image, ImageDraw


def draw(state):
    rows = state["grid"]
    image = Image.new("RGB", (896, 576), "#08223b")
    pen = ImageDraw.Draw(image)
    size = min(850 // len(rows[0]), 452 // len(rows))
    left, top = (896 - size * len(rows[0])) // 2, (596 - size * len(rows)) // 2
    colors = {"#": "#53687b", ".": "#124366", "s": "#ffb748", "b": "#51dbc8"}
    for char, weight in state["weights"].items():
        colors[char] = "#a0aec7" if weight == "item_heavy" else "#986445"
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            a, b = left + size*x, top + size*y
            pen.rounded_rectangle((a, b, a+size-2, b+size-2), radius=3, fill=colors[char])
            if char in state["weights"]:
                pen.text((a+size//2, b+size//2), char, fill="white", anchor="mm", font_size=size//2)
    for key, letter in (("small", "s"), ("big", "b")):
        positions = [(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == letter]
        if positions:
            x, y = (min if state[key][2] else max)(positions, key=lambda p: p[0])
            u, v = left + size*x + size//2, top + size*y + size//2
            pen.ellipse((u-4, v-4, u+4, v+4), "#13243c")
    pen.text((24, 15), "FISH FILLETS NG", fill="#eaf5ff", font_size=24)
    count = state["small"][0] + state["big"][0]
    pen.text((865, 18), f"Escaped   {count} / 2", anchor="ra", fill="#c9eef5", font_size=20)
    pen.text((24, 541), "SMALL FISH     u d l r", fill=colors["s"], font_size=16)
    pen.text((870, 541), "BIG FISH     U D L R", anchor="ra", fill=colors["b"], font_size=16)
    return np.asarray(image)
