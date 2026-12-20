from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://play.js13kgames.com/get-the-flock-outta-here/"
DIGEST = "bda83488232cfea073d860aeab244b83d145d424eb251285f87bdb84445bbc34"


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
