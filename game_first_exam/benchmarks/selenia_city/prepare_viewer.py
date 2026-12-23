"""Prepare the pinned selenia-city replay viewer at image build time."""
import hashlib
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen
import zipfile


def fetch(url, digest):
    with urlopen(url, timeout=40) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"viewer dependency changed: {url}")
    return data


def selenia_city(root):
    # The exact artwork, viewer source and PIXI runtime shipped with this referee.
    target = Path("/native/target")
    shutil.copytree(target / "classes/view/assets", root / "assets", dirs_exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        ts = Path(tmp) / "ts"
        shutil.copytree(target / "classes/ts", ts)
        for jar in (target / "dependency").glob("*.jar"):
            with zipfile.ZipFile(jar) as sdk:
                for name in sdk.namelist():
                    if name == "view/lib/pixi6.js":
                        (root / "pixi6.js").write_bytes(sdk.read(name))
                    elif name.startswith("view/core/") and name.endswith(".js"):
                        (ts / "core").mkdir(exist_ok=True)
                        (ts / "core" / Path(name).name).write_bytes(sdk.read(name))
        binary = Path(tmp) / "esbuild"
        data = fetch("https://registry.npmjs.org/@esbuild/linux-x64/-/linux-x64-0.25.11.tgz",
                     "e9e893cfe6a327b97b8d749a2d477d7379ef87eb576b88e03e91b7d07ec935e0")
        with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
            binary.write_bytes(archive.extractfile("package/bin/esbuild").read())
        binary.chmod(0o755)
        subprocess.run([binary, ts / "graphics/ViewModule.ts", "--bundle", "--format=iife",
                        "--global-name=Selenia", f"--outfile={root}/viewer.js"], check=True)


if __name__ == "__main__":
    dest = Path("/opt/replay")
    dest.mkdir(parents=True, exist_ok=True)
    selenia_city(dest)
    (dest / "ready").touch()
