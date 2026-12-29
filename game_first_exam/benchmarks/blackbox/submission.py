"""Read back a sealed controller without following links or importing it."""

import os
import stat

MAX_SOURCE = 1024 * 1024


def read_controller(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= MAX_SOURCE:
            raise ValueError("controller.py must be a nonempty regular file up to 1 MiB")
        data = source.read(MAX_SOURCE + 1)
        if len(data) != info.st_size:
            raise ValueError("controller.py changed during collection")
        return data
