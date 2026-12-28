"""Show the original WebGL screen, with the bottom row flipped to display coordinates."""
import base64
import numpy as np
from PIL import Image


def draw(surface):
    frame = Image.frombytes("RGBA", (256, 256), base64.b64decode(surface))
    frame = frame.transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert("RGB")
    return np.asarray(frame.resize((512, 512), Image.Resampling.BICUBIC))
