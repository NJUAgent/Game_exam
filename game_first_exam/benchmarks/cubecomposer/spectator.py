"""Render current and target stacks from the trusted episode."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PALETTE = {"R": "#dc5545", "B": "#925d41", "C": "#168d99", "O": "#f3913c", "Y": "#f3ca50"}
DARK = "#173044"
HEADER = ImageFont.load_default(size=24)
TEXT = ImageFont.load_default(size=17)


def draw(state):
    image = Image.new("RGB", (864, 592), "#ebf0f0")
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 864, 58), fill=DARK)
    d.text((24, 14), "CUBE COMPOSER", fill="white", font=HEADER)
    progress = f"Level {state['level']}/{state['levels']}    Move {state['tick']}    {state['status']}"
    d.text((835, 18), progress, fill="white", font=TEXT, anchor="ra")
    for x, title in [(226, "CURRENT"), (638, "TARGET")]:
        d.text((x, 73), title, fill=DARK, font=TEXT, anchor="ma")
    height = 432 // len(state["target"])
    for row, (current, target) in enumerate(zip(state["current"], state["target"])):
        y = 101 + row * height
        tallest = max(map(len, current + target))
        size = min(35, (height - 19) // tallest)
        for center, wall in [(226, current), (638, target)]:
            d.rounded_rectangle((center - 194, y, center + 194, y + height - 7),
                                8, fill="#d3efe1" if current == target else "white")
            pitch = size + 3
            for i, stack in enumerate(wall):
                x = center - len(wall) * pitch // 2 + i * pitch
                for j, c in enumerate(stack):
                    bottom = y + height - 14 - j * size
                    d.rectangle((x, bottom - size + 1, x + size - 1, bottom),
                                fill=PALETTE[c])
                    if size >= 19:
                        d.text((x + size // 2, bottom - size // 2), c, font=TEXT,
                               fill=DARK if c in "YO" else "white", anchor="mm")
    last = state["program"][-1] if state["program"] else "Ready"
    d.text((28, 550), last, fill=DARK, font=TEXT)
    d.text((834, 550), f"Cleared  {state['cleared']} / {state['levels']}", fill=DARK,
           font=TEXT, anchor="ra")
    return np.asarray(image)
