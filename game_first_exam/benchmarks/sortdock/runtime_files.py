"""Fetch and verify the unmodified js13k release, A-Frame and both font resources."""

from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://play.js13kgames.com/backorder-storehouse/"
FILES = {
    URL: ("page.html", "7623d9ff48edfc89e528d2ea26c15f79bdfc307bbe9593b6042a00d9f56c6b6e"),
    "https://play.js13kgames.com/2019/webxr/aframe.js":
        ("aframe.js", "cf0a97fb4e82aa4eb2148575c47e538bcee653057ffbc62f1c19eb0250026aa0"),
    "https://cdn.aframe.io/fonts/Roboto-msdf.json":
        ("Roboto-msdf.json", "217b4e06b3a9caf5d07c72deb8aeefd95e99176467b2a06199c3b7dee319be04"),
    "https://cdn.aframe.io/fonts/Roboto-msdf.png":
        ("Roboto-msdf.png", "b738616df3178050bb52f980b7ecebd15b91f2269612812408103498eb862ebd"),
}


def validate(root):
    files = {}
    for url, (name, checksum) in FILES.items():
        path = root / name
        if sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Unexpected release file: {name}")
        files[url] = path
    return files


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    for url, (name, _) in FILES.items():
        request = Request(url, headers={"User-Agent": "GameExam/1.0"})
        with urlopen(request, timeout=60) as response:
            (root / name).write_bytes(response.read())
    validate(root)
