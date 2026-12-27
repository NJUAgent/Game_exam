import numpy as np
from PIL import Image, ImageDraw, ImageFont

from metric_rules import TARGETS

COLORS = {"g": "#63e6be", "y": "#ffd675", "r": "#f87573", "b": "#73abff"}


def draw(s, family, steps, limit):
    _, max_left, minimum = TARGETS[family]
    image = Image.new("RGB", (800, 480), "#101c2b")
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((14, 14, 504, 466), 18, "#1c2f47")
    pen.ellipse((64, 45, 454, 435), outline="#3d5067", width=1)

    def label(x, y, text, size, color="#eaf4fb", anchor="la"):
        pen.text((x, y), text, color, font=ImageFont.load_default(size=size), anchor=anchor)

    def marble(x, y, color, radius):
        pen.ellipse((x-radius, y-radius, x+radius, y+radius), COLORS[color], outline="#0c2234")
        label(x, y, color.upper(), radius, "#121c30", "mm")

    for c, x, y in s["chain"]:
        marble(259 + (x-500)*0.56, 240 + (y-350)*0.56, c, 11)
    marble(259, 240, s["loaded"], 19)
    marble(259, 278, s["next"], 11)
    label(530, 38, "ZUMA", 26, "#63e6be")
    label(530, 79, family.upper(), 19)
    goal = f"Left <= {max_left}   Match >= {minimum}" if max_left else "Clear the chain"
    label(530, 120, goal, 18, "#ffd675")
    for i, line in enumerate([f"Marbles left   {s['left']}", f"Removed   {s['removed']}",
                              f"Best match   {s['largest']}", f"Lead   {s['lead']} / 191",
                              f"Turn   {steps} / {limit}"]):
        label(530, 172+i*43, line, 20)
    label(530, 413, s["status"], 24, "#f87573" if s["lost"] else "#63e6be")
    return np.asarray(image)
