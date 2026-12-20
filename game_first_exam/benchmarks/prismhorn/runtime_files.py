"""Install only the verified external script and its MIT licence."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import tarfile
import time
from urllib.request import urlopen

REV = "40791ac9895486bedf8d0ab09104828d2421d83d"
URL = "https://codeload.github.com/onefreeman1337/prismhorn-js13k/tar.gz/" + REV
ARCHIVE = "392ab9da2bdeb9cf3629d4dcc730d05259b5ad81b3bf7c809ea2c9d4be3caa79"
FILES = {
    "g.js": "4eab20a56ba203adc72493cfb80b7bc8f2f349b4c05a6c20458ae8b9e4aaa8ff",
    "LICENSE.txt": "a840bddecf72bc2e25378a942942ea7e4549a74b59f15a4605540ead0ec380e9",
}


def download():
    for attempt in range(4):
        try:
            with urlopen(URL, timeout=90) as response:
                return response.read(8_000_000)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def validate(root):
    for name, digest in FILES.items():
        if sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected PRISMHORN dependency: {name}")


def install(root):
    data = download()
    if sha256(data).hexdigest() != ARCHIVE:
        raise ValueError("PRISMHORN archive checksum mismatch")
    root.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        for name in FILES:
            member = archive.getmember(f"prismhorn-js13k-{REV}/Product_Release/{name}")
            if not member.isfile():
                raise ValueError("Expected regular file")
            (root / name).write_bytes(archive.extractfile(member).read())
    validate(root)


if __name__ == "__main__":
    install(Path(sys.argv[1]))
