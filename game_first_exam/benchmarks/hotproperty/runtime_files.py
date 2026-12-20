"""Build the external Hot Property engine without application or music assets."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.request import urlopen

REV = "19857b3c8086eae47267ecdb8b1665fd1e27fdc4"
GAME = "https://codeload.github.com/edulazaro/hot-property/tar.gz/" + REV
TSC = "https://registry.npmjs.org/typescript/-/typescript-5.9.3.tgz"
ARCHIVES = {
    GAME: "99eaa0d32b9ff4b713506d29e97bce63120eb6dae7a8f85fe143f0689a232117",
    TSC: "10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3",
}
MODULES = ("constants", "layout", "logic", "state", "texts", "types")
BUILD = "9a91e5bd0a7d6f882d06ef598b7ccfb7c1a4dc4fe836ab1e364a690b59e5e861"

# Node resolves explicit relative module filenames after type-only imports disappear.
COMPILE = r"""
const fs = require('node:fs');
const ts = require(process.argv[1]);
for (const name of process.argv.slice(2)) {
    const code = ts.transpileModule(fs.readFileSync(name + '.ts', 'utf8'), {
        compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 }
    }).outputText;
    fs.writeFileSync(name + '.mjs', code.replace(/from "([.][./a-z]+)"/g, 'from "$1.mjs"'));
}
"""


def download(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=90) as response:
                return response.read(16_000_000)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def install(root):
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        for url, expected in ARCHIVES.items():
            data = download(url)
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Archive changed: {url}")
            with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
                if url == GAME:
                    prefix = "hot-property-" + REV + "/"
                    for name in MODULES:
                        src = prefix + f"src/game/{name}.ts"
                        (tmp / f"{name}.ts").write_bytes(archive.extractfile(src).read())
                    (root / "LICENSE.md").write_bytes(archive.extractfile(prefix + "LICENSE.md").read())
                else:
                    compiler = tmp / "typescript.js"
                    compiler.write_bytes(archive.extractfile("package/lib/typescript.js").read())
        subprocess.run(["node", "-e", COMPILE, compiler, *MODULES], cwd=tmp, check=True)
        for name in MODULES:
            (root / f"{name}.mjs").write_bytes((tmp / f"{name}.mjs").read_bytes())


def digest(root):
    h = sha256()
    for f in sorted(root.iterdir()):
        h.update(f.name.encode() + b"\x00")
        h.update(sha256(f.read_bytes()).digest())
    return h.hexdigest()


def validate(root):
    if digest(root) != BUILD:
        raise ValueError("Unexpected Hot Property build. Install in a clean directory.")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    install(output)
    validate(output)
