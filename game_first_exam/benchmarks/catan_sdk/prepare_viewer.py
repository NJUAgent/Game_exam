"""Build the offline Catan viewer from checksum-verified assets."""
import hashlib
from pathlib import Path
from urllib.request import urlopen


def fetch(url, digest):
    with urlopen(url, timeout=40) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"viewer dependency changed: {url}")
    return data


def catan_sdk(root):
    # Use the SDK's web viewer locally. Never navigate to the public site at runtime.
    assets = root / "assets"
    assets.mkdir(exist_ok=True)
    for name, digest in {
        "index-LSkAY8Ht.js": "31cc1155ea32e509f1c31a5707a872f8147088d38cdf2d0dbac4a9b6643bbd89",
        "index-_vSOM9wD.css": "fa8ff27233aa568af2e01e5c50c7b297c913590d05f9d2a177cc54eabc9f574c",
        "clayHex.gif": "2276abbdf88093b96167166ac48e67d76b097e9b9b18dd85b46ed40b00c70473",
        "desertHex.gif": "65151b2fe1b815b5d56c6546aa7f12b2be462b7ce074a9420cd4a38f1bdc8a4e",
        "oreHex.gif": "fb6d847c1d21a66644d0ce1f65e4037c0c48a90dcfdae8b7db8f0861b4fc2bc0",
        "sheepHex.gif": "60a8c262a4fc98e68fe8d4de3b4004009a6eaa60c0cde3833e131cb25823d874",
        "wheatHex.gif": "1e2da4b71a61b444643da3deefee71f3fb7cd1bfe5a73fbbf4cc672323547b25",
        "woodHex.gif": "16e20a28ef7f1b2b6158e4fb453c0b8570699a0add4bac5c752051e7577de0c4",
    }.items():
        (assets / name).write_bytes(fetch("https://catan.bot/assets/" + name, digest))
    (root / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="/assets/index-_vSOM9wD.css">'
        '<div id="root"></div><script type="module" src="/assets/index-LSkAY8Ht.js"></script>'
    )


if __name__ == "__main__":
    dest = Path("/opt/replay")
    dest.mkdir(parents=True, exist_ok=True)
    catan_sdk(dest)
    (dest / "ready").touch()
