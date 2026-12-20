import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#122336")
    pen = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=17)
    pen.text((24, 20), f"SAILS    {family.upper()}      Cash  {s['cash']} / {s['goal']}      Actions  {steps}/{limit}",
             "white", font=ImageFont.load_default(size=22))
    goods = ["Wheat", "Cotton", "Tools", "Spices", "Gold"]
    for i, name in enumerate(["PORT"] + goods):
        pen.text((32+125*i, 72), name, "#79efcf", font=font)
    for i, market in enumerate(s["ports"]):
        y = 110 + 34*i
        if s["port"] == i:
            pen.rounded_rectangle((20, y-5, 776, y+24), 6, "#276880")
        pen.text((32, y), str(i), "white", font=font)
        if market is None:
            if s["phase"] == "survey":
                caption = "Surveyed" if i in s["visited"] else "Not yet surveyed"
            else:
                caption = "Visited" if i in s["visited"] else "Away"
            pen.text((157, y), caption, "#7ca2b9", font=font)
            continue
        for j, name in enumerate(goods, 1):
            v = market.get(name)
            pen.text((32+125*j, y), f"{v['p']} x {v['q']}" if v else "-", "white", font=font)
    if "delivery_steps" in s:
        info = f"Deliveries   {len(s['delivery_steps'])}         Next deadline   {s['due'] or 'Complete'}"
        pen.text((32, 404), info, "#79efcf", font=font)
    if s.get("phase") == "survey":
        info = f"PORT SURVEY     {len(s['visited'])} / {len(s['ports'])}      Visit every port, then return to 0"
        pen.text((32, 404), info, "#79efcf", font=font)
    elif "ledger" in s:
        book = s["ledger"]
        info = (f"Profitable goods   {len(book['profits'])}       Units   {book['units']}       "
                f"Suppliers   {len(book['suppliers'])}       Customers   {len(book['customers'])}")
        pen.text((32, 404), info, "#79efcf", font=font)
    for j, text in enumerate(["HOLD"]+[str(s["hold"].get(k, 0)) for k in goods]):
        pen.text((32+125*j, 433), text, "#ffcb75", font=font)
    return np.asarray(im)
