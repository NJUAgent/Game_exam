"""Download the three pinned private-simulator inputs to a local asset directory."""
import argparse
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen


ASSETS = {
    "gpt_gameprocess.py": (
        "https://raw.githubusercontent.com/Louanna1208/LLMs-Exploration/"
        "d6a685c8219ef5cbe01fe83939fcfba05f064397/Alchemy2/experiment/gpt_gameprocess.py",
        "4b7abc2977e39e0ec454bea2dead248377d5981cd448629e312381f9d6c77f0c",
    ),
    "alchemy2Gametree.json": (
        "https://osf.io/download/679ad53eb3296a1ed4446236/",
        "897e36c0354a1ddad607bcb556da9fd5f3bb6464ae395642281471a74366a16a",
    ),
    "alchemy2CombinationTable.csv": (
        "https://osf.io/download/679ad51e4636b75f4d445f80/",
        "392f4668c2859361d7a6311414fe36ebb8cfc5c7128b679e390370143ed3ff25",
    ),
}
MAX_ASSET_BYTES = 8 * 1024 * 1024


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    target = parser.parse_args().directory
    target.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in ASSETS.items():
        file = target / name
        if file.is_file() and sha256(file.read_bytes()).hexdigest() == digest:
            continue
        with urlopen(url, timeout=45) as response:
            data = response.read(MAX_ASSET_BYTES + 1)
        if len(data) > MAX_ASSET_BYTES or sha256(data).hexdigest() != digest:
            raise ValueError(f"unexpected upstream file: {name}")
        temporary = file.with_suffix(file.suffix + ".tmp")
        temporary.write_bytes(data)
        temporary.replace(file)


if __name__ == "__main__":
    main()
