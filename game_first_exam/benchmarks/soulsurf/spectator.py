import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#10172d")
    p = ImageDraw.Draw(im)
    scale = 27
    colors = {"#": "#405373", "B": "#869abb", "*": "#ffbc42", "E": "#0da089",
              "G": "#d35265", "D": "#7154a9", "!": "#da743d", "^": "#ce3664"}
    for y, row in enumerate(s["rows"]):
        for x, c in enumerate(row):
            if c == ".":
                continue
            u, v = 32+x*scale, 42+y*scale
            p.rounded_rectangle((u-13,v-13,u+12,v+12), 3, colors[c])
            if c != "#":
                p.text((u,v), c, "#ffffff", font=ImageFont.load_default(size=16), anchor="mm")
    for x,y,d in s["beams"]:
        u,v = 32+x*scale,42+y*scale
        if d & 1:
            p.line((u,v-14,u,v+14), "#ff5277", 2)
        if d & 2:
            p.line((u-14,v,u+14,v), "#ff5277", 2)
    for x,y,_,_,kind,free,active,_,_ in s["bodies"]:
        if not 0 <= x <= 256 or not 0 <= y <= 224:
            continue
        u,v = 32+x*scale/16,42+y*scale/16
        p.rounded_rectangle((u-10,v-12,u+10,v+12), 5,
                            "#e58b24" if active else "#5385ad" if free else "#373b54")
        p.text((u,v), str(kind), "white", font=ImageFont.load_default(size=15), anchor="mm")
    if s["host"] < 0 or s["binding"]:
        x,y = s["soul"][:2]
        u,v = 32+x*scale/16,42+y*scale/16
        p.ellipse((u-8,v-8,u+8,v+8), "#81f9ed")
    for i, line in enumerate(["Soul Surf", f"Course  {s['level']}",
                              f"Tokens left  {sum(r.count('*') for r in s['rows'])}",
                              f"Frame  {s['frame']}", f"Orders  {steps} / {limit}", s["status"]]):
        p.text((518, 60+i*60), line, "#79e8d2" if i in (0,5) else "#ffffff",
               font=ImageFont.load_default(size=30 if not i else 22))
    return np.asarray(im)
