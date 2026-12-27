"""Draw the current optical state and the upstream wavefront trace for audit."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK, PAPER, GOLD, TEAL = "#142939", "#e6f4f6", "#ffca79", "#59e8d1"


def draw(state):
    image = Image.new("RGB", (880, 560), INK)
    d = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=22)
    body = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=12)
    d.text((24, 16), "QUANTUM   /   PHOTONS", PAPER, font=title)
    d.text((412, 19), f"MAP   {state['map']} / {state['total']}       ACTION   {state['tick']}", GOLD, font=body)
    d.text((798, 19), state["status"], TEAL, font=body)
    rows = state["grid"]
    w, h = len(rows[0]), len(rows)
    unit = min(68, 620 // w, 470 // h)
    left, top = (660 - unit*w) // 2, 298 - unit*h // 2
    def center(x, y):
        return left + x*unit + unit//2, top + y*unit + unit//2

    for y in range(h):
        for x in range(w):
            l, t = left + x*unit, top + y*unit
            d.rectangle((l,t,l+unit-1,t+unit-1), fill="#203e50", outline=INK)
            if state["fixed"][y][x] != ".":
                d.rectangle((l+1,t+1,l+unit-2,t+unit-2), outline="#7398aa")
    reading = state["reading"]
    if reading:
        for x, y, u, v in reading["rays"]:
            d.line([center(x,y), center(u,v)], fill=GOLD, width=3)
    r = unit//4
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            a,b = center(x,y)
            box=(a-r,b-r,a+r,b+r)
            if c in ">v<^":
                d.ellipse(box,fill=GOLD)
                d.text((a,b), c, INK, font=body, anchor="mm")
            elif c in 'DXg':
                d.rectangle(box, fill={"D":TEAL, "X":"#fc8a78", "g":"#b3adff"}[c])
                d.text((a,b), c, INK, font=body, anchor="mm")
            elif c!='.':
                dx, dy = {"=":(r, 0), "/":(r, -r), "|":(0, r), "\\":(r, r),
                          "~":(r, 0), "+":(r, -r), ":":(0, r), "-":(r, r)}[c]
                d.line((a-dx,b-dy,a+dx,b+dy), fill=TEAL if c in "~+:-" else PAPER, width=4)
    stock = state["stock"]
    legend = [("Source", GOLD), ("D    Detector", TEAL), ("X    Mine", "#fc8a78"),
              ("Outline    Fixed", "#91aec0"), ("Stock", GOLD),
              (f"Mirrors       {stock['mirror']}", PAPER), (f"Splitters     {stock['splitter']}", TEAL),
              (f"Glass          {stock['glass']}", "#b3adff")]
    for n,(label,color) in enumerate(legend):
        d.text((675,68+29*n),label,color,font=body)
    d.text((675,321),"Detected", PAPER,font=title)
    if reading:
        p=sum(hit["probability"] for hit in reading["hits"])
        d.text((675,356), f"{100*p:.1f}%", TEAL,font=title)
        for n,hit in enumerate(reading["hits"]):
            d.text((675,398+n*25),f"({hit['i']}, {hit['j']})    {100*hit['probability']:.1f}%",PAPER,font=body)
    else:
        d.text((675,356),"Awaiting pulse",GOLD,font=body)
    return np.asarray(image)
