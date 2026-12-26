"""Install pinned Debian Bookworm fonts and their copyright notices at image build time."""

import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request


PACKAGES = {
    "fonts-wqy-zenhei/fonts-wqy-zenhei_0.9.45-8_all.deb": "cfed2c29164ff2f133e40ed2046610b172b8618d174840936ac4ec9b6fd668e7",
    "fonts-dejavu/fonts-dejavu-core_2.37-6_all.deb": "8892669e51aab4dc56682c8e39d8ddb7d70fad83c369344e1e240bf3ca22bb76",
}


def install():
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "fonts.deb"
        for package, digest in PACKAGES.items():
            url = "https://deb.debian.org/debian/pool/main/f/" + package
            with urllib.request.urlopen(url, timeout=90) as response, archive.open("wb") as out:
                shutil.copyfileobj(response, out)
            with archive.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"font archive digest mismatch: {package}")
            subprocess.run(["dpkg-deb", "-x", archive, "/opt/hsplines/fonts"], check=True)


if __name__ == "__main__":
    install()
