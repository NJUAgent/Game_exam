"""Render native telemetry over successive control inputs."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(state, route):
    image = Image.new("RGB", (800, 496), "#0c1728")
    d = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=23)
    body = ImageFont.load_default(size=17)
    cyan, orange, white, gray = "#55edd3", "#ffb375", "#f1f8ff", "#a3b5d2"
    d.text((30, 24), "MISSION CONTROL   /   " + state["mission"], white, font=title)
    d.text((505, 27), state["outcome"].upper(), cyan, font=body)
    d.text((30, 83), "ALTITUDE  (km)", cyan, font=body)
    d.text((277, 83), "SPEED  (km/s)", orange, font=body)
    d.rectangle((30, 124, 475, 394), fill="#0d2035", outline="#274468")
    for i in range(1, 6):
        d.line((30, 124 + 45*i, 475, 124 + 45*i), fill="#203854")
    for i in range(1, 10):
        d.line((30 + 44*i, 124, 30 + 44*i, 394), fill="#203854")
    for col, low, color in ((0, 100_000, cyan), (1, 8_000, orange)):
        ceiling = max(low, max(t[col] for t in route))
        points = [(32 + i*440 / max(1, len(route)-1), 392 - max(0, t[col])*262 / ceiling)
                  for i, t in enumerate(route)]
        if len(points) >= 2:
            d.line(points, fill=color, width=3)
        x, y = points[-1]
        d.ellipse((x-4, y-4, x+4, y+4), fill=color)
        d.text((30 + col*247, 410), f"{route[-1][col] / 1000:,.2f}", color, font=title)
    entries = [
        ("MISSION TIME", f"{round(state['seconds']):,} s"),
        ("STAGE", f"{state['stage']} / {state['stages']}"),
        ("STAGE FUEL", f"{round(state['fuel']):,} kg"),
        ("PERIAPSIS", state["periapsis"]),
        ("APOAPSIS", state["apoapsis"]),
        ("SCORE", f"{round(state['score'] * 100)} / 100"),
    ]
    for i, (key, value) in enumerate(entries):
        if value is None:
            value = "-"
        elif not isinstance(value, str):
            value = f"{value/1000:,.1f} km"
        d.text((505, 83 + i*62), key, gray, font=body)
        d.text((505, 104 + i*62), value, white, font=title)
    return np.array(image)
