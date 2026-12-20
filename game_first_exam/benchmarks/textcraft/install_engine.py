"""Extract the pinned CPU engine without model providers or replay artwork."""

import hashlib
import io
from pathlib import Path
import sys
import urllib.request
import zipfile

REVISION = "7fce69a450f130dfee39967a355176d2d987f09a"
SHA256 = "fb04755cfc004493c52e7559964f8a8425aba19d659e4f0bdace6cde29f0b2e0"


def install(dest):
    url = f"https://codeload.github.com/tiptreesystems/textcraft/zip/{REVISION}"
    with urllib.request.urlopen(url, timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("TextCraft source checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            relative = name.removeprefix(f"textcraft-{REVISION}/")
            if name.endswith("/") or not relative.startswith(("textcraft/", "LICENSE")):
                continue
            if relative.startswith(("textcraft/replay/", "textcraft/teacher/")):
                continue
            path = dest / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(name))


if __name__ == "__main__":
    install(Path(sys.argv[1]))
