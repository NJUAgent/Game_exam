"""Load checksum-pinned game modules and Three.js without executing package scripts."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import tarfile
import time
from urllib.request import urlopen

REV = "3b01b4af9c11913206943eb696a863a3c64c87a9"
SOURCE = "https://codeload.github.com/clydejuniorscripts/sushi-paws-conveyor-clash/tar.gz/" + REV
SOURCE_SHA = "7d024c484b769c8c212b98b3817643aff483dac7252bed22757672b58fe26730"
THREE = "https://cdn.jsdelivr.net/npm/three@0.180.0/"
FILES = {
    "examples/jsm/geometries/RoundedBoxGeometry.js":
        "c1b7c9bd2cddff2e3f3a0723f618a3d364a47450e3d25771d21faed88410bec8",
    "LICENSE": "bfe119ea4fd413f5f7ca3fcd63adb0c4a073ed39daa2fe7d3e6b769e21272601",
    "package.json": "aa42494664dba4cf76d89c6975ee38321a402f09a048672e190bad6f13beec93",
    "build/three.core.js": "eb077d2417f61d3e6d9264c317cabc4ea35769ed6b0ab533067292a550784c20",
    "build/three.module.js": "c8211c69345d2e9949dc7a8ac969380497aa0600a5a8ac6a459c8cd02dd9cb8a",
}
BUILD = "bd2ee087c995039b05dfa3b68bcbf4a35c937c9f05a03f409c09462a87ce15fc"


def get(url, expected):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=90) as res:
                data = res.read(3_000_000)
            if sha256(data).hexdigest() != expected:
                raise ValueError("Unexpected dependency content")
            return data
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def install(root):
    def store(name, data):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def module(name):
        store("node_modules/three/" + name, get(THREE + name, FILES[name]))

    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(module, key) for key in FILES]
        with tarfile.open(fileobj=BytesIO(get(SOURCE, SOURCE_SHA)), mode="r:gz") as archive:
            for member in archive:
                if not member.isfile():
                    continue
                rel = Path(member.name).relative_to("sushi-paws-conveyor-clash-" + REV)
                if ".." in rel.parts:
                    raise ValueError("Bad member name")
                if rel.name == "SceneManager.js":
                    # Never instantiate the WebGL renderer in a headless session.
                    store(rel, b"export const SceneManager = null;\n")
                    continue
                if rel.name == "RestaurantLogo.js":
                    continue
                if (str(rel) in ("package.json", "LICENSE") or
                        (rel.parts[0] == "src" and rel.suffix == ".js" and rel.name != "main.js")):
                    store(rel, archive.extractfile(member).read())
        for job in jobs:
            job.result()


def digest(root):
    h = sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(str(path.relative_to(root)).encode() + b"\x00")
        h.update(sha256(path.read_bytes()).digest())
    return h.hexdigest()


def validate(root):
    if digest(root) != BUILD:
        raise ValueError("Unexpected Sushi Paws build")


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    validate(Path(sys.argv[1]))
