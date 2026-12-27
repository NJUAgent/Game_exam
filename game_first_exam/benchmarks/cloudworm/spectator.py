import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    image = Image.new("RGB", (800, 480), "#0d1327")
    pen = ImageDraw.Draw(image)
    text = ImageFont.load_default(size=18)
    mint = "#67edce"
    yellow = "#ffcf63"
    red = "#fe597e"
    cold, warm = "#46bfff", "#ff8b36"

    def xy(x, y):
        return 36 + x * 7 / 6, 48 + y * 7 / 6

    def body(item, fill, border):
        x, y = item["x"], item["y"]
        pen.rounded_rectangle([xy(x, y), xy(x+item["w"], y+item["h"])],
                              radius=3, fill=fill, outline=border, width=2)

    pen.text((36, 14), f"RAINWORMHOLE   /   {family.upper()}", mint, font=text)
    pen.text((764, 14), f"{steps} / {limit}      {s['status']}", "white", font=text, anchor="ra")
    for row, tiles in enumerate(s["grid"]):
        for col, cell in enumerate(tiles):
            x, y = xy(24*col, 24*row)
            rect = (x, y, x+27, y+27)
            if cell in "#=":
                pen.rectangle(rect, "#354362" if cell == "#" else "#8695bd")
                pen.line((x+1, y+1, x+26, y+1), "#526180" if cell == "#" else "#e2edff", 2)
            elif cell == "^":
                pen.polygon([(x+2, y+27), (x+14, y+4), (x+26, y+27)], red)
            elif cell == "B":
                pen.rounded_rectangle((x+2, y+20, x+25, y+27), 3, mint if s["gate"] else yellow)
            elif cell == "|":
                pen.line((x+14, y, x+14, y+26), "#c186fb", 4)
            elif cell == "G":
                if s["gate"]:
                    pen.rectangle(rect, outline=mint)
                else:
                    pen.rectangle(rect, "#743550", red)
                    pen.line((x+5, y+5, x+22, y+22), red, 2)
            elif cell in "LR":
                pen.rectangle(rect, "#354362")
                pen.ellipse((x+4, y+4, x+24, y+24), red if cell == "L" else yellow)
    x, y = xy(*s["exit"])
    pen.rounded_rectangle((x-13, y-32, x+13, y), 6, "#164e55", mint, width=3)
    for x1, y1, x2, y2 in s["beams"]:
        pen.line([xy(x1, y1), xy(x2, y2)], red, width=3)
    for portal, color in zip(s["portals"], (cold, warm)):
        if portal:
            x, y = xy(portal["px"], portal["py"])
            dx, dy = portal["ny"]*16, portal["nx"]*16
            pen.line((x-dx, y-dy, x+dx, y+dy), color, 7)
            pen.line((x-dx, y-dy, x+dx, y+dy), "white", 2)
    for obj in s["patrols"]:
        body(obj, "#a33464", red)
    for obj in s["crates"]:
        body(obj, "#3b4e60" if obj["hv"] else "#aa793d", yellow)
    player = s["player"]
    body(player, "#e5f5ff", "#9ddedb")
    x, y = xy(player["x"]+8.5, player["y"]+10)
    pen.polygon([(x, y-5), (x+7*player["face"], y), (x, y+5)], "#16213f")
    pen.text((36, 447), f"Tick  {s['frames']}      Facing  " + ("right" if player["face"] > 0 else "left"),
             "#a2b3d3", font=text)
    for label, x, color, portal in zip(("COLD", "WARM"), (485, 637), (cold, warm), s["portals"]):
        coords = f"{portal['cx']}, {portal['cy']}" if portal else "--"
        pen.text((x, 447), f"{label}  {coords}", color, font=text)
    return np.asarray(image)
