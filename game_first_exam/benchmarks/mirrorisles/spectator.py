import numpy as np
from PIL import Image, ImageDraw


def draw(s):
    cells=s["cells"]
    size=30
    im=Image.new("RGB", (size*len(cells[0]), 40+size*len(cells)), "#142635")
    d=ImageDraw.Draw(im)
    d.text((12,13),f"MIRROR ISLES   |   {s['status']}   |   move {s['tick']}",fill="white")
    for y,row in enumerate(cells):
        for x,c in enumerate(row):
            l=x*size;t=40+y*size
            d.rectangle((l,t,l+size-1,t+size-1),fill="#366577" if "_" in c else "#b8b197",outline="#737c77")
            if "o" in c:d.ellipse((l+3,t+3,l+26,t+26),fill="#e69b45")
            if "r" in c:d.ellipse((l+9,t+7,l+21,t+23),outline="white",width=2)
            if "=" in c:d.rectangle((l+2,t+2,l+27,t+27),outline="#6c5442",width=2)
            if "c" in c:d.rectangle((l+6,t+6,l+23,t+23),outline="white",width=2)
            if "P" in c:d.ellipse((l+7,t+6,l+23,t+24),fill="#254c43",outline="white",width=2)
            if any(k in c for k in "/\\\x60'"):
                flip="/" in c or "'" in c
                d.line((l+4,t+(25 if flip else 4),l+25,t+(4 if flip else 25)),fill="#287c98",width=4)
                d.text((l+2,t+1),c,fill="black")
            if any(k in c for k in "~#*"):d.rectangle((l+4,t+4,l+25,t+25),fill="#ad5738" if "*" in c else "#6c5442")
    return np.asarray(im)
