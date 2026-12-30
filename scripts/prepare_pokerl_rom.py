"""Build the local-only PokeRL ROM layer from a legally acquired cartridge dump."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile

import files_image

SHA256 = "5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b"
IMAGE = "localhost/game-exam:pokerl-rom-1@sha256:cbfa664d4780518bf7f61ba038e436d3f651869a0eab1a01b497837923321d78"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    data = args.rom.read_bytes()
    if len(data) != 1048576 or hashlib.sha256(data).hexdigest() != SHA256:
        parser.error("expected the pinned 1 MiB USA/EU Pokemon Red cartridge image")

    # Invoke the shared deterministic OCI packager in a private source tree.
    # Keep both the payload and its metadata outside the publication registry.
    with tempfile.TemporaryDirectory() as directory:
        files_image.ROOT = Path(directory)
        files_image.PACKAGES = ("localhost/game-exam", "localhost/game-exam")
        root = files_image.ROOT / "images/pokerl-rom"
        root.mkdir(parents=True)
        (root / "VERSION").write_text("1")
        (root / "FILES.json").write_text(json.dumps({
            "source": "images/pokerl-rom", "image": IMAGE,
            "files": {"PokemonRed.gb": SHA256},
        }))
        source = root / "PokemonRed.gb"
        source.write_bytes(data)
        source.chmod(0o600)
        archive = io.BytesIO()
        digest = files_image.archive("pokerl-rom", archive)
        if files_image.tag("pokerl-rom") + "@" + digest != IMAGE:
            raise SystemExit("unexpected local OCI manifest " + digest)
        subprocess.run(["docker", "load", "-q"], input=archive.getvalue(), check=True)
        print(IMAGE)


if __name__ == "__main__":
    main()
