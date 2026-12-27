"""Top-down audit view of the native collision mesh and live server positions."""
from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK, PANEL = "#0b1422", "#122034"
BRIGHT, MUTED, LINE = "#f3f8ff", "#94afc8", "#2a425c"
GREEN, GOLD, RED, CYAN = "#58edb7", "#ffcf65", "#ff7466", "#73d8fc"


@lru_cache
def font(size):
    return ImageFont.load_default(size=size)


def label(draw, point, text, size=15, fill=BRIGHT, anchor="lm"):
    draw.text(point, text, fill=fill, font=font(size), anchor=anchor)


class Course:
    def __init__(self, family, layout):
        self.layout = layout
        points = [point for _, _, poly in layout["blocks"] for point in poly]
        xs, zs = zip(*points)
        self.cx, self.cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
        self.scale = min(532 / (max(xs) - min(xs)), 516 / (max(zs) - min(zs)))

        image = Image.new("RGB", (1200, 1152), INK)
        draw = ImageDraw.Draw(image)
        for x in range(12, 1200, 40):
            for y in range(16, 1152, 40):
                draw.circle((x, y), 1.55, fill="#1c3349")

        # Merge adjacent convex faces before outlining the playfield.
        for category in ("floor", "edge"):
            mask = Image.new("L", image.size)
            for _, top, poly in layout["blocks"]:
                if (top > 0) == (category == "edge"):
                    ImageDraw.Draw(mask).polygon([(2 * x, 2 * z) for x, z in map(self.project, poly)], fill=255)
            image.paste("#357279" if category == "floor" else "#91beba", (0, 8), mask)
            image.paste("#509c9a" if category == "floor" else "#d3e1d9", (0, 0), mask)
        self.back = Image.new("RGB", (896, 576), PANEL)
        self.back.paste(image.resize((600, 576), Image.Resampling.LANCZOS))
        d = ImageDraw.Draw(self.back)
        d.line((600, 0, 600, 576), fill=LINE)
        label(d, (628, 36), "N E V E R B A L L", 17, CYAN)
        label(d, (628, 84), family.capitalize(), 40)
        for y in (122, 366, 508):
            d.line((628, y, 866, y), fill=LINE)
        label(d, (628, 151), "COIN VALUE", 14, MUTED)
        label(d, (628, 251), "TIME LEFT", 14, MUTED)
        label(d, (628, 396), "TILT", 14, MUTED)
        label(d, (746, 396), "SPEED", 14, MUTED)
        for i, (value, color) in enumerate(((1, GOLD), (5, RED), (10, CYAN))):
            d.circle((640 + 82 * i, 541), 6, color)
            label(d, (655 + 82 * i, 541), str(value), 16)

    def project(self, point):
        x, z = point
        return (300 + (x - self.cx) * self.scale, 288 + (z - self.cz) * self.scale)

    def draw(self, state, recent):
        frame = self.back.copy()
        d = ImageDraw.Draw(frame)
        color = GREEN if state["open"] else GOLD
        for (x, y, z), radius in self.layout["goals"]:
            p = self.project((x, z))
            r = radius * self.scale
            d.circle(p, r, fill="#194943" if state["open"] else "#2c4754", outline=color, width=3)
            d.circle(p, r * .56, outline=color, width=1)
        for (x, y, z), value in state["items"]:
            p = self.project((x, z))
            r = max(4, self.scale * .15)
            d.circle(p, r + 1, fill="#1f5056")
            d.circle(p, r, {1: GOLD, 5: RED, 10: CYAN}[value])
            d.circle((p[0] - .3 * r, p[1] - .3 * r), r * .23, fill=BRIGHT)

        path = [self.project((x, z)) for x, _, z in recent]
        for i, (a, b) in enumerate(zip(path, path[1:])):
            d.line([a, b], fill="#addad7", width=1 + i // 3)
        x, z = path[-1]
        r = max(5, state["radius"] * self.scale)
        d.circle((x + 1, z + 2), r + 2, fill="#153547")
        d.circle((x, z), r, fill="#b6cfdb")
        d.circle((x - .16 * r, z - .23 * r), .78 * r, fill=BRIGHT)

        coins, required = state["coins"], self.layout["required"]
        label(d, (628, 187), f"{coins} / {required}", 29, color)
        d.rounded_rectangle((628, 213, 866, 220), 3, LINE)
        if coins:
            d.rounded_rectangle((628, 213, 628 + 238 * min(coins / required, 1), 220), 3, color)
        remaining = self.layout["limit"] - state["elapsed"]
        label(d, (628, 286), f"{remaining:.2f} s", 29)
        status = state["status"]
        caption = {"PLAY": "Gate open" if state["open"] else "Gate locked",
                   "GOAL": "Goal reached", "FALL": "Fell off", "TIME": "Time expired"}[status]
        label(d, (628, 332), caption, 20, RED if status in ("TIME", "FALL") else color)

        d.circle((668, 450), 38, INK, LINE, 2)
        d.line((630, 450, 706, 450), fill=LINE)
        d.line((668, 412, 668, 488), fill=LINE)
        tx, tz = state["tilt"]
        d.circle((668 + 1.2 * tx, 450 + 1.2 * tz), 6, CYAN)
        label(d, (746, 441), f'{math.hypot(*state["velocity"]):.2f}', 28)
        label(d, (746, 473), "m/s", 16, MUTED)
        return np.asarray(frame)
