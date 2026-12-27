"""Build the isolated simulator from verified upstream archives."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import tarfile
import urllib.request

SOURCES = (
    ("https://codeload.github.com/js13kGames/404-mission/tar.gz/aab44ef3a6a79b193ab7353bb67cdb5fa4e3e9d5",
     "7ebd296a2c01699810d667cfb6d3f564389814ffd694ac227606caa8712af89b"),
    ("https://registry.npmjs.org/typescript/-/typescript-5.8.3.tgz",
     "72e75dbeb92c2e6eb9a34cb59d74fab5c2ee6f32a0324a89405f6165d5a08374"),
)


def fetch(url, digest):
    with urllib.request.urlopen(url, timeout=90) as stream:
        data = stream.read()
    if sha256(data).hexdigest() != digest:
        raise ValueError("Invalid upstream archive")
    return data


def build(game, compiler):
    for payload, folder in [(game, "upstream"), (compiler, "compiler")]:
        with tarfile.open(fileobj=BytesIO(payload), mode="r:gz") as archive:
            for member in archive:
                name = member.name.split("/", 1)[-1]
                if not member.isfile() or ".." in Path(name).parts or Path(name).is_absolute():
                    continue
                if name not in {"LICENSE", "LICENSE.txt", "lib/typescript.js"} and not (
                    name.startswith("src/js/") and name.endswith(".ts")
                ):
                    continue
                path = Path(folder, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.extractfile(member).read())
    subprocess.run(["node", str(Path(__file__).with_name("build.cjs"))], check=True)


if __name__ == "__main__":
    build(*(fetch(*pair) for pair in SOURCES))
