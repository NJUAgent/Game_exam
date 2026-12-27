import numpy as np
from PIL import Image, ImageDraw


def draw(s):
    im=Image.new("RGB",(320,260),"#131324")
    d=ImageDraw.Draw(im)
    for y,row in enumerate(s["tiles"]):
        for x,tile in enumerate(row):
            a,b=x*8,y*8
            if tile=="#":d.rectangle((a,b,a+7,b+7),fill="#414469",outline="#535982")
            if tile=="^":d.polygon([(a,b+7),(a+4,b),(a+7,b+7)],fill="#d7c3e8")
            if tile=="v":d.polygon([(a,b),(a+4,b+7),(a+7,b)],fill="#d7c3e8")
    if s["passed"] < len(s["gates"]):
        d.rectangle(s["gates"][s["passed"]], outline="#eac059", width=1)
    for x,y,w,h,*_ in s["objects"]:d.rectangle((x,y,x+w,y+h),fill="#ec6f77")
    x,y=s["goal_px"];d.ellipse((x,y,x+11,y+11),fill="#f3d767")
    x,y=s["position"];d.rectangle((x+4,y+2,x+12,y+17),fill="#7cdbe4")
    d.text((6,241),f"VVVVVV    {s['status']}    step {s['tick']}    progress {s['progress']:.0%}", fill="white")
    return np.asarray(im.resize((640,520),Image.Resampling.NEAREST))
