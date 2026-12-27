from hashlib import sha256
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://raw.githubusercontent.com/wesmcd6/tank/2d2156173b762705f0e1d094ec37a0b430ddc944/index.html"
DIGEST = "3429f733047d2b29fc7ceda0bf15a4bf5a866608a918a40ee905c58dc00019c6"


def validate(root):
    page = root / "index.html"
    if sha256(page.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected upstream release")
    return page


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    with urlopen(Request(URL, headers={"User-Agent": "GameExam/1.0 (+https://github.com/LAMDA-NeSy/Game_exam)"}), timeout=60) as response:
        (root / "index.html").write_bytes(response.read())
    validate(root)
