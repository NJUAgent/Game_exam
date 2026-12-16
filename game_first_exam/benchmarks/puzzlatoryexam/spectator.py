import numpy as np
from PIL import Image, ImageDraw, ImageFont


def draw(s, family, steps, limit):
    im = Image.new("RGB", (800, 480), "#161b32")
    p = ImageDraw.Draw(im)

    def xy(x, y):
        return 25 + x*.64, 48 + y*.64

    for y, row in enumerate(s["rows"]):
        for x, c in enumerate(row):
            if c == "#":
                u,v = xy(x*50, y*50)
                p.rounded_rectangle((u,v,u+31,v+31), 2, "#40516f")
    for key, tone, label in [("gravity","#7b65d1","G"), ("time","#118f96","T")]:
        for x,y,_ in s[key]:
            u,v = xy(x,y)
            p.ellipse((u-14,v-14,u+14,v+14), tone)
            p.text((u,v),label, "white", font=ImageFont.load_default(size=18), anchor="mm")
    x,y,opened = s["exit"]
    u,v = xy(x,y)
    p.ellipse((u-16,v-23,u+16,v+23), outline="#67f2ac" if opened else "#8d97ad",width=4)
    for x,y,inverted,active in s["slots"]:
        u,v = xy(x,y)
        p.rectangle((u-17,v-17,u+17,v+17), outline="#83f5cf" if active else "#fa776e", width=3)
    for _,x,y,_,inverted,_ in s["cubes"]:
        u,v = xy(x,y)
        p.rounded_rectangle((u-14,v-14,u+14,v+14), 5, "#e8f0ff" if inverted else "#b98654")
    x,y,_,_,left,up,inv,_ = s["hero"]
    u,v = xy(x,y)
    color = "#8de0fb" if inv else "#fac254"
    p.rounded_rectangle((u-8,v-22,u+8,v+22), 5, color)
    w = v + (20 if up else -20)
    p.ellipse((u-12,w-12,u+12,w+12),color)
    z = u + (-6 if left else 6)
    p.ellipse((z-2,w-2,z+2,w+2), "#212741")
    lines=["PUZZLATORY",f"Room  {s['level']}",f"Tick  {s['frame']}",f"Flips  {s['flips']}",
           f"Time gates  {s['visited']}",f"Orders  {steps} / {limit}",s["status"]]
    for i,line in enumerate(lines):
        p.text((570, 50+i*54),line,"#87efdc" if i in (0,6) else "white",
               font=ImageFont.load_default(size=24 if i==0 else 20))
    return np.asarray(im)
