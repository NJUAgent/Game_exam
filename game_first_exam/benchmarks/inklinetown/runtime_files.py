"""Install the original headless simulator and the runtime subset of its lockfile."""

from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256, sha512
from io import BytesIO
from pathlib import Path
import sys
import tarfile
import time
from urllib.request import urlopen

REV = "e67c0e6205695ebaac134d59b8210ec660754e34"
TOWN = "https://codeload.github.com/SandroMaglione/inkline-town/tar.gz/" + REV
SOURCE_SHA = "6f3c46a7f375d587c6c4c4437291ff293ad3f6b87e13f5f2e6175eece605463d"
# pnpm-lock.yaml integrity (sha512), checked before extracting each dependency.
PACKAGES = {
    "@typeonce/ritmo": ("0.29.0",
        "8sgbKUmr5aLa68kPePxq3DaAOj380s7dLsGS31mDGDWaqVhAEGP/ftr6RItRGLieKex+Sme2qO+co0cmlsTBzg=="),
    "@typeonce/ritmo-math": ("0.29.0",
        "NjRoUSc9IHRwPt03JUUw1k++Xw8hIYWSgh/4AratKT29/wV7ViLPa6Db6vGUmZxvgQrkzvkbqqxqouGjN1AVNw=="),
    "effect": ("4.0.3",
        "LoWn/Uwwx0JjHSDmBAAahx8sB+klzM6vsZovnbYowBNw6B4QScJLRLBByO61plvNiycx7HPN8FnsWUCu0eXW5w=="),
}
BUILD = "cc2793182341ed73bae0b6cdc7c3ab501141e9c1c46fcb9c7346e785308bcb10"


def download(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=120) as response:
                return response.read(32_000_000)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def extract(data, folder, prefix, source=False):
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        for item in archive:
            if not item.isfile():
                continue
            path = Path(item.name).relative_to(prefix)
            if ".." in path.parts:
                raise ValueError("Unsafe archive path")
            keep = (path.parts[:2] == ("src", "game") and path.suffix == ".ts" if source
                    else path.parts[0] == "dist" and path.suffix == ".js")
            if keep or str(path) in ("LICENSE", "NOTICE", "package.json"):
                target = folder / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(item).read())


def install(root):
    def fetch(name):
        if name == "town":
            data = download(TOWN)
            if sha256(data).hexdigest() != SOURCE_SHA:
                raise ValueError("Inkline Town archive changed")
            extract(data, root, "inkline-town-" + REV, source=True)
        else:
            version, integrity = PACKAGES[name]
            file = name.split("/")[-1] + "-" + version + ".tgz"
            data = download(f"https://registry.npmjs.org/{name}/-/{file}")
            if b64encode(sha512(data).digest()).decode() != integrity:
                raise ValueError(f"Integrity mismatch for {name}")
            extract(data, root / "node_modules" / name, "package")

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, ("town", *PACKAGES)))


def digest(root):
    result = sha256()
    for file in sorted(p for p in root.rglob("*") if p.is_file()):
        result.update(file.relative_to(root).as_posix().encode() + b"\0")
        result.update(sha256(file.read_bytes()).digest())
    return result.hexdigest()


def validate(root):
    if digest(root) != BUILD:
        raise ValueError("Unexpected Inkline Town files. Reinstall into an empty directory.")


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    install(destination)
    validate(destination)
