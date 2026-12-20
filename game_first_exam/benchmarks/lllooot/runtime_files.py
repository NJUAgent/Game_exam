"""Build the pinned 7DRL TypeScript engine without a browser or asset pipeline."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import http.client
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.request import urlopen


REV = "85ae99f18ddf667d873a9f72547c5d26f4405d68"
MODULES = (
    "achievements", "animation", "color-preset", "controllers", "create-map",
    "game-map", "game", "guard", "my-matrix", "popups", "random", "render",
    "tilesets", "types", "ui",
)
# Digest of LICENSE followed by the above TypeScript sources in order.
SOURCES = "3718400102e00a3a6016efc838e923d87c414837e461c6d5c0361ef1ec49e2de"
ARCHIVES = {
    "game.tgz": (f"https://codeload.github.com/mcneja/7drl-2023/tar.gz/{REV}", None),
    "seedrandom.tgz": (
        "https://registry.npmjs.org/seedrandom/-/seedrandom-3.0.5.tgz",
        "f217e14961edb2a61f23b3eaee7477578021f0db15f69941a866e9f55e518544"),
    "typescript.tgz": (
        "https://registry.npmjs.org/typescript/-/typescript-4.9.5.tgz",
        "6e2faae079c9047aa921e8a307f0cec0da4dc4853e20bb31d18acc678f5bf505"),
}
# Only the compiled game, its MIT notice and seedrandom stay in the image.
COMPILED = "566c731adbf704bb47013bfec5dd4d697025381ccac16262d4baa7211295e1bc"


def download(url, size):
    for retry in range(3):
        try:
            with urlopen(url, timeout=90) as response:
                data = response.read(size)
                if len(data) == size or int(response.headers.get("Content-Length", len(data))) != len(data):
                    raise OSError("Incomplete or oversized download")
                return data
        except (OSError, http.client.HTTPException):
            if retry == 2:
                raise
            time.sleep(2 + 3 * retry)


def archive(name, cache):
    url, digest = ARCHIVES[name]
    if cache is not None:
        data = (cache / name).read_bytes()
    else:
        data = download(url, 64_000_000)
    if digest and sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected {name}")
    return tarfile.open(fileobj=BytesIO(data), mode="r:gz")


def extract(bundle, path):
    member = bundle.getmember(path)
    if not member.isfile() or member.size > 16_000_000:
        raise ValueError(f"Unexpected member {path}")
    with bundle.extractfile(member) as f:
        return f.read()


def validate(folder):
    files = ["LICENSE", "seedrandom.js", "audio.js"] + [f"{name}.js" for name in MODULES]
    digest = sha256(b"".join((folder / name).read_bytes() for name in files)).hexdigest()
    if digest != COMPILED:
        raise ValueError(f"Unexpected LLLOOOT! runtime {digest}")


def source_files(cache):
    if cache is None:
        # Request just the source modules. The repository also hosts large audio files.
        files = ["LICENSE"] + [f"src/{m}.ts" for m in MODULES]
        root = f"https://raw.githubusercontent.com/mcneja/7drl-2023/{REV}/"
        try:
            with ThreadPoolExecutor(max_workers=6) as pool:
                license_text, *modules = pool.map(lambda f: download(root + f, 500_000), files)
            return license_text, dict(zip(MODULES, modules))
        except (OSError, http.client.HTTPException):
            pass  # Fall back to the pinned source archive, with the same source digest.
    with archive("game.tgz", cache) as game:
        root = f"7drl-2023-{REV}/"
        license_text = extract(game, root + "LICENSE")
        sources = {m: extract(game, f"{root}src/{m}.ts") for m in MODULES}
    return license_text, sources


def build(output, cache=None):
    output.mkdir(parents=True, exist_ok=True)
    license_text, sources = source_files(cache)
    if sha256(license_text + b"".join(sources.values())).hexdigest() != SOURCES:
        raise ValueError("Unexpected 7DRL sources")
    (output / "LICENSE").write_bytes(license_text)
    with archive("seedrandom.tgz", cache) as random:
        (output / "seedrandom.js").write_bytes(extract(random, "package/seedrandom.js"))
    (output / "audio.js").write_text("exports.Howler = {stop() {}};\n")

    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        with archive("typescript.tgz", cache) as ts:
            (work / "typescript.js").write_bytes(extract(ts, "package/lib/typescript.js"))
        for module, data in sources.items():
            source = data.decode()
            if module == "game":
                source = source.replace("function initState(", "function initState(seed:string, ")
                source = source.replace("const rng = new RNG();", "const rng = new RNG(seed);")
                source += "\nexport { initState, updateControllerState };\n"
            elif module == "tilesets":
                source = re.sub(r"require\('url:[^']+'\)", "''", source)
            elif module == "animation":
                source = source.replace("require('tween-functions')", "{}")
            elif module == "random":
                source = source.replace('from "seedrandom"', 'from "./seedrandom"')
            (work / f"{module}.ts").write_text(source)
        subprocess.run(["node", str(Path(__file__).with_name("compile.cjs").resolve()),
                        str(output.resolve()), *MODULES], cwd=work, check=True)
    validate(output)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
