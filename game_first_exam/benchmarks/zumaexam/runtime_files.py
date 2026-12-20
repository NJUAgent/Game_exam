from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://skyisaakash.github.io/Zuma/lib/bundle.js"
DIGEST = "58b3f2a148c31421fee6e72f5beb3b45226356676a764dc1bd6b83034326360e"


def validate(root):
    page = root / "bundle.js"
    if sha256(page.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected upstream release")
    return page


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    with urlopen(Request(URL, headers={"User-Agent": "GameExam/1.0 (+https://github.com/LAMDA-NeSy/Game_exam)"}), timeout=60) as response:
        (root / "bundle.js").write_bytes(response.read())
    validate(root)
