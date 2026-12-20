import numpy as np
from PIL import Image, ImageDraw, ImageFont

from metric_rules import TARGETS

ROOMS = {"💀": "FIGHT", "👿": "ELITE", "😈": "BOSS", "💰": "CACHE", "💖": "HEAL",
         "🤑": "SHOP", "❓": "UNKNOWN"}


def draw(s, family, steps, limit):
    _, hero, floor, hp, gold, cards = TARGETS[family]
    image = Image.new("RGB", (800, 480), "#171931")
    pen = ImageDraw.Draw(image)

    def label(x, y, text, size=17, color="#f4eef6", anchor="la"):
        pen.text((x, y), text, color, font=ImageFont.load_default(size=size), anchor=anchor)

    label(26, 22, "CARDICE", 22, "#f7b76b")
    label(158, 26, family.upper(), 16, "#bebbdc")
    label(770, 36, f"{hero.upper()}    FLOOR {s['floor']} / {floor}    STEP {steps} / {limit}", 16,
          anchor="rm")
    for x, name, value, target in [(24, "LIFE", s["hp"], hp), (278, "GOLD", s["gold"], gold),
                                    (532, "CARDS", len(s["deck"]), cards)]:
        pen.rounded_rectangle((x, 65, x+240, 117), 11, "#2a3050")
        label(x+12, 81, name, 16, "#bebbdc")
        label(x+224, 90, f"{value} / {target}", 20, "#79e1b5" if value >= target else "#f7b76b", "rm")

    if s["view"] == "sm":
        label(27, 147, "OPEN PATHS", 19)
        for col, room in s["paths"]:
            x = 25+(col-1)*188
            pen.rounded_rectangle((x, 202, x+173, 334), 16, "#3b3668")
            label(x+86, 239, str(col), 28, "#f7b76b", "mm")
            label(x+86, 289, ROOMS.get(room, "UNKNOWN"), 18, anchor="mm")
    else:
        if s["view"] == "sg":
            enemy, life, maximum, shield, poison = s["enemy"]
            label(26, 143, f"Turn {s['turn']}   Enemy {enemy.upper()}   HP {life} / {maximum}   Shield {shield}   Poison {poison}")
            for i, (face, burn, stun) in enumerate(s["dice"]):
                x = 26+55*i
                pen.rounded_rectangle((x, 176, x+43, 216), 7,
                                      "#f98372" if burn else "#a594d9" if stun else "#fbebcb")
                label(x+22, 196, str(face), 21, "#171931", "mm")
            choices = s["hand"]
        elif s["view"] == "screen-end":
            label(400, 247, "RUN COMPLETE" if s["hp"] else "DEFEAT", 28, anchor="mm")
            choices = []
        else:
            label(26, 172, "CHOOSE A CARD" if "offer" in s else "SHOP", 21)
            choices = s.get("offer", s.get("shop", []))
        for i, (key, condition, effects, *price) in enumerate(choices):
            label(28, 230+27*i, f"{i+1}     {key.upper()}", 16, "#f7b76b")
            label(133, 230+27*i, condition or "any", 16, "#b8b8fc")
            label(250, 230+27*i, effects.replace("|", " ").replace(",", "   "), 16)
            if price:
                label(713, 230+27*i, str(price[0]), 16, "#f7b76b")

    label(26, 439, s["status"], 18, "#79e1b5" if s["status"] != "LOSS" else "#f98372")
    return np.asarray(image)
