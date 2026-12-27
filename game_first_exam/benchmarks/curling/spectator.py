"""Draw local delivery coordinates without the upstream artwork."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(state):
    image = Image.new("RGB", (768, 512), "#10233e")
    d = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=24)
    body = ImageFont.load_default(size=18)
    sheet, last = state["sheet"], state["last"]
    d.rectangle((30, 0, 285, 511), fill="#e8f4ff")

    def pixel(x, y):
        return 157 + x * 53, 138 + (sheet["tee"] - y)*53

    def spot(x, y, r, color):
        d.ellipse((x-r, y-r, x+r, y+r), fill=color)

    for radius, color in [(97, "#3467bb"), (65, "white"), (32, "#de4561"), (8, "white")]:
        spot(157, 138, radius, color)
    d.line((30, 138, 285, 138), fill="#506981")
    d.line((157, 0, 157, 511), fill="#506981")
    d.line((30, 477, 285, 477), fill="#c3425a", width=4)
    trail = sheet["path"] or sheet["preview"]
    if len(trail) > 1:
        d.line([pixel(x, y) for x, y in trail], fill="#11a6ad", width=3)
    for stone in sheet["stones"]:
        if not stone["removed"]:
            x, y = pixel(stone["x"], stone["y"])
            spot(x, y, 9, "#34445a")
            spot(x, y, 6, "#e94657" if stone["team"] == "red" else "#ffd230")
    x, y = pixel(sheet["target"]["x"], sheet["target"]["y"])
    d.ellipse((x-12, y-12, x+12, y+12), outline="#03948b", width=3)
    d.text((323, 42), "CURLING    /    CHALLENGE", "white", font=title)
    rows = [("DRILL", sheet["id"]), ("TARGET MEDAL", sheet["goal"]), ("TRIES LEFT", state["attempts_left"]),
            ("PHASE", sheet["phase"]), ("CHARGE", f"{sheet['charge'] * 100:.1f}%"),
            ("TRAVEL FRAMES", sheet["travel_frames"]), ("LAST MEDAL", last["medal"] if last else "-"),
            ("SCORE", f"{state['score'] * 100:g} / 100")]
    for i, (label, value) in enumerate(rows):
        d.text((325, 109 + i*48), label, "#9ab4cf", font=body)
        d.text((526, 107 + i*48), str(value).upper(), "#56e6da", font=body)
    return np.array(image)
