from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://play.js13kgames.com/swing-a-cat/"
DIGEST = "a139c8f433b60a51704e1f7c3724515553f81161e04bb5809b3df0fa7da8a34e"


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
