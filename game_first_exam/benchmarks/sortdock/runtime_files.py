from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://play.js13kgames.com/backorder-storehouse/"
DIGEST = "7623d9ff48edfc89e528d2ea26c15f79bdfc307bbe9593b6042a00d9f56c6b6e"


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
