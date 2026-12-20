"""Draw the public terrain observations at each decision for the audit replay."""
import numpy as np
from PIL import Image, ImageDraw


def draw(state):
    image = Image.new("RGB", (896, 576), "#122238")
    pen = ImageDraw.Draw(image)
    scale = min(860 / state["width"], 480 / state["height"])
    ox = int((896 - scale * state["width"]) / 2)
    oy = int((612 - scale * state["height"]) / 2)
    palette = {"#": "#516989", "=": "#5fa08c", "+": "#ebaf64", "~": "#429ec5", "!": "#fb7b5b"}
    for y, row in enumerate(state["grid"]):
        for x, t in enumerate(row):
            if t in palette:
                pen.rectangle((ox+x*8*scale, oy+y*8*scale, ox+(x+1)*8*scale, oy+(y+1)*8*scale), palette[t])
    for name, x, y in state["objects"]:
        u, v = ox + scale*x, oy + scale*y
        pen.rectangle((u-8, v-18, u+8, v+1), "#fee088" if name == "exit" else "#b5b2ef")
        pen.text((u-14, v-34), name, fill="white", font_size=13)
    for _, x, y, direction, _ in state["birds"]:
        u, v = ox + scale*x, oy + scale*y
        pen.ellipse((u-4, v-11, u+4, v), "#f2faf8", "#182035")
        pen.ellipse((u-4, v-14, u+4, v-7), "#283951", "#d1dae3")
        pen.ellipse((u+direction*5-2, v-10, u+direction*5+2, v-8), "#fbb963")
    pen.text((18, 15), f"PINGUS    Frame {state['frame']}    Saved {state['rescued']} / {state['quota']}"
             f"    Lost {state['lost']}", fill="#eaf4ff", font_size=21)
    pen.text((18, 548), "      ".join(f"{k.upper()} {v}" for k, v in state["skills"].items()),
             fill="#f5cd8c", font_size=15)
    return np.asarray(image)
