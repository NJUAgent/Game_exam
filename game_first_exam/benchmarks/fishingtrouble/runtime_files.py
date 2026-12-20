"""Fetch and verify the author's Fishing Trouble HTML5 release at build time."""

from hashlib import sha256
from pathlib import Path
import sys
import time
from urllib.request import urlopen

URL = "https://html-classic.itch.zone/html/3712461/game.js"
EXPECTED = "5a5aee95f63e4ce12b12abe8f4973fb71682a24c9319932605dd07d561a5c182"


def validate(folder):
    if sha256((folder / "game.js").read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Unexpected Fishing Trouble release")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            with urlopen(URL, timeout=45) as response:
                source = response.read(4_000_000)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3 + 4*attempt)
    if sha256(source).hexdigest() != EXPECTED:
        raise ValueError("Release checksum mismatch")
    (folder / "game.js").write_bytes(source)
    validate(folder)
