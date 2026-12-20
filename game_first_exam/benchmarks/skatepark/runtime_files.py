"""Install a verified external build. No package manager or lifecycle scripts."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.request import urlopen

REV = "5215314c86de30a16f5a6d027f8f84c171852293"
PARK = "https://codeload.github.com/StarKnightt/skate-park/tar.gz/" + REV
NPM = "https://registry.npmjs.org"
ARCHIVES = {
    PARK: "5a1ca7354013308a0500671aebfffcba0c96e52ac6d57ebde503c7a317a53e6a",
    f"{NPM}/three/-/three-0.186.1.tgz":
        "8cd068708ea44f2c73c944b1cead2ba2f0d5c15c8fc194e5700f4e4f4a033fe7",
    f"{NPM}/three-mesh-bvh/-/three-mesh-bvh-0.9.16.tgz":
        "114cd1686832f6dbfd10fc7f9789c3a68c6c6059ad7a14e2ead5c88c473c5e1c",
    f"{NPM}/typescript/-/typescript-5.9.3.tgz":
        "10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3",
}
MODULES = ("core/util", "core/settings", "core/input", "world/parkBuilder", "world/park",
           "world/collision", "player/recovery", "player/physics", "player/tricks")
BUILD = "4ff0e54627b55b1a3e50022b6641a75a423b99eeed644a309142dc14a699b8df"

# Resolve relative ESM imports as Node filenames after TypeScript removes type-only imports.
COMPILE = r"""
const fs = require('node:fs');
const ts = require(process.argv[1]);
for (const source of process.argv.slice(2)) {
    const js = ts.transpileModule(fs.readFileSync(source + '.ts', 'utf8'), {
        compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 }
    }).outputText;
    fs.writeFileSync(source + '.mjs', js.replace(/from '([.][./a-zA-Z]+)'/g, "from '$1.mjs'"));
}
"""


def download(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=90) as response:
                return response.read(24_000_000)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def store(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def install(root):
    with tempfile.TemporaryDirectory() as work:
        compiler = Path(work) / "typescript.js"
        for url, expected in ARCHIVES.items():
            data = download(url)
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Archive changed: {url}")
            with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
                if url == PARK:
                    for module in MODULES:
                        src = f"skate-park-{REV}/src/{module}.ts"
                        store(root / f"{module}.ts", archive.extractfile(src).read())
                    continue
                package = url.split("/")[-3]
                if package == "typescript":
                    store(compiler, archive.extractfile("package/lib/typescript.js").read())
                    continue
                for entry in archive:
                    if not entry.isfile():
                        continue
                    path = Path(entry.name).relative_to("package")
                    if ".." in path.parts:
                        raise ValueError("Invalid npm archive member")
                    if (path.name in ("package.json", "LICENSE", "LICENSE.md")
                            or (package == "three-mesh-bvh" and path.parts[0] == "src")
                            or str(path) in ("build/three.module.js", "build/three.core.js",
                                             "examples/jsm/utils/BufferGeometryUtils.js")):
                        store(root / "node_modules" / package / path, archive.extractfile(entry).read())
        subprocess.run(["node", "-e", COMPILE, compiler, *MODULES], cwd=root, check=True)


def digest(root):
    h = sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(str(path.relative_to(root)).encode() + b"\x00")
        h.update(sha256(path.read_bytes()).digest())
    return h.hexdigest()


def validate(root):
    if digest(root) != BUILD:
        raise ValueError("Unexpected skatepark dependencies. Rebuild into an empty directory.")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    install(output)
    validate(output)
