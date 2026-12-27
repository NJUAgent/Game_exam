from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://play.js13kgames.com/death-estate/"
DIGEST = "9cbe9cc0cb90b353c5b04ae74f03392b0c366acd81fb69646633a68def9deea0"


def validate(root):
    page = root / "page.html"
    if sha256(page.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected upstream release")
    return page


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    with urlopen(Request(URL, headers={"User-Agent": "GameExam/1.0 (+https://github.com/LAMDA-NeSy/Game_exam)"}), timeout=60) as response:
        (root / "page.html").write_bytes(response.read())
    validate(root)
