"""Compact replay for native games with text or vector observations."""
import json
from textwrap import wrap

import numpy as np
from PIL import Image, ImageDraw


def scoreboard(game, adapter):
    image = Image.new("RGB", (640, 360), "#102335")
    pen = ImageDraw.Draw(image)
    pen.text((20, 16), game, fill="#76e0c1")
    observation = adapter.observe()
    fields = {key: value for key, value in observation.items() if not key.endswith("base64")}
    content = json.dumps([adapter.metrics(), fields], ensure_ascii=True)[:1500]
    for number, line in enumerate(wrap(content, 96)[:17]):
        pen.text((20, 44 + number * 17), line, fill="#f4f7ff")
    return np.asarray(image)
