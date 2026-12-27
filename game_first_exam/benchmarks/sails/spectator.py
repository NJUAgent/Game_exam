"""Decode the most recent 720 x 480 frame drawn by the game itself."""
from base64 import b64decode
from io import BytesIO

import numpy as np
from PIL import Image


def draw(frame):
    with Image.open(BytesIO(b64decode(frame))) as image:
        return np.asarray(image.convert("RGB"))
