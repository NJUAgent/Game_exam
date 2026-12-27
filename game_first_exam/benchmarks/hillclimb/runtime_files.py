"""Install the pinned upstream Python package and its game sprites at build time."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tarfile import open as tar_open
from urllib.request import urlopen

REVISION = "a696c230e6cc68c34803768b10c18e78ccbdb66a"
SHA256 = "8e258e18a745807b4599fae7d3922504d86cddb585b9d4be7b67fd8fafe5a37b"


if __name__ == "__main__":
    url = "https://codeload.github.com/alexzh3/hillclimbracing/tar.gz/" + REVISION
    with urlopen(url, timeout=90) as stream:
        archive = stream.read()
    if sha256(archive).hexdigest() != SHA256:
        raise ValueError("Source digest mismatch")
    with tar_open(fileobj=BytesIO(archive)) as tar:
        for member in tar:
            path = Path(*Path(member.name).parts[1:])
            if not member.isfile() or path.is_absolute() or ".." in path.parts:
                continue
            if path == Path("LICENSE"):
                path = Path("hill_racing_env/LICENSE")
            elif path.parts[:1] != ("hill_racing_env",) or path.suffix not in (".png", ".py"):
                continue
            dest = Path(__file__).parent / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(tar.extractfile(member).read())
