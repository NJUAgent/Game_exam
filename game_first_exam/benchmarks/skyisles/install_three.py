"""Install the two required files from the upstream lockfile's Three.js archive."""

import base64
import hashlib
import io
from pathlib import Path
import sys
import tarfile
import urllib.request

URL = "https://registry.npmjs.org/three/-/three-0.179.1.tgz"
SHA512 = "5y/elSIQbrvKOISxpwXCR4sQqHtGiOI+MKLc3SsBdDXA2hz3Mdp3X59aUp8DyybMa34aeBwbFTpdoLJaUDEWSw=="


if __name__ == "__main__":
    target = Path(sys.argv[1])
    if len(sys.argv) == 3:
        archive = Path(sys.argv[2]).read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=90) as response:
            archive = response.read()
    if hashlib.sha512(archive).digest() != base64.b64decode(SHA512):
        raise ValueError("Unexpected Three.js archive checksum")
    target.mkdir(exist_ok=True, parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as files:
        (target / "three.core.mjs").write_bytes(files.extractfile("package/build/three.core.js").read())
        (target / "THREE-LICENSE").write_bytes(files.extractfile("package/LICENSE").read())
