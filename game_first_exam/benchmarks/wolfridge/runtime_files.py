"""Retrieve the two public browser dependencies, pinned to Om Life Games' build."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import sys
import time

BASE = 'https://html-classic.itch.zone/html/20721175/'
FILES = {
    "upstream.html": ("index.html?v=1795298219", "634a5598aac65252eaf3a1d6eab9485728d73b2f56a9e5320c83bf17e6d5411d"),
    "three.min.js": ("three.min.js", "9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2"),
}


def validate(folder):
    for name, (_, expected) in FILES.items():
        if sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected Wolf Ridge dependency {name}")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    for name, (suffix, expected) in FILES.items():
        for attempt in range(3):
            try:
                with urlopen(BASE + suffix, timeout=45) as response:
                    data = response.read(2_000_000)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(3 + 4 * attempt)
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Version drift in {name}")
        (output / name).write_bytes(data)
    validate(output)
