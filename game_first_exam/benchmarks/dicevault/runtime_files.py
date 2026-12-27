from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

FILES = {
    "page.html": ("https://play.js13kgames.com/cardice/",
                  "4d2911925f8958f83f5b2d9a01d3c9e83eb5693fdbeb9a30e7bb7f0a4d9c5993"),
    "dom.mjs": ("https://cdn.jsdelivr.net/npm/linkedom@0.18.12/worker.js",
                "196efeb17c260e001979dbc54a3c30e701a881c6e8a3eedaddc5ad83c99ee5ff"),
}


def validate(root):
    for name, (_, digest) in FILES.items():
        if sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected release of {name}")
    return root / "page.html"


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    for name, (url, _) in FILES.items():
        with urlopen(Request(url, headers={"User-Agent": "GameExam/1.0 (+https://github.com/NJUAgent/Game_exam)"}), timeout=60) as response:
            (root / name).write_bytes(response.read())
    validate(root)
