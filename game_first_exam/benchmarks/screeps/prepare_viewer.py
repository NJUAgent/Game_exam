"""Prepare the pinned screeps replay viewer at image build time."""
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile
from urllib.request import urlopen


def fetch(url, digest):
    with urlopen(url, timeout=40) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"viewer dependency changed: {url}")
    return data


def screeps(root):
    for name, version, digest in (
        ("renderer", "1.7.1", "e56b374c1390cd0f119c600ef99211a64bad441c3826cdd5f774b0eecf122638"),
        ("renderer-metadata", "1.7.2", "d2f8dda8ee76546d348841e5ade4f0c301f8894184989b4573b53849665a1346"),
    ):
        url = f"https://registry.npmjs.org/@screeps/{name}/-/{name}-{version}.tgz"
        with tarfile.open(fileobj=BytesIO(fetch(url, digest)), mode="r:gz") as archive:
            for member in archive:
                if member.isfile() and (member.name.startswith("package/images/") or
                                        member.name == f"package/dist/{name}.js"):
                    (root / Path(member.name).name).write_bytes(archive.extractfile(member).read())


if __name__ == "__main__":
    dest = Path("/opt/replay")
    dest.mkdir(parents=True, exist_ok=True)
    screeps(dest)
    (dest / "ready").touch()
