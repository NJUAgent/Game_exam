"""Install the three verified npm dependencies. The game itself is always external."""
from base64 import b64encode
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile
import urllib.request

DEPS = {
    "react": ("19.2.3", "Ku/hhYbVjOQnXDZFv2+RibmLFGwFdeeKHFcOTlrt7xplBnya5OGn/hIRDsqDiSUcfORsDC7MPxwork8jBwsIWA=="),
    "zustand": ("5.0.11", "fdZY+dk7zn/vbWNCYmzZULHRrss0jx5pPFiOuMZ/5HJN6Yv3u+1Wswy/4MpZEkEGhtNH+pwxZB8OKgUBPzYAGg=="),
    "typescript": ("5.9.3", "jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw=="),
}


def install():
    for name, (version, digest) in DEPS.items():
        url = f"https://registry.npmjs.org/{name}/-/{name}-{version}.tgz"
        with urllib.request.urlopen(url, timeout=90) as stream:
            payload = stream.read()
        if b64encode(hashlib.sha512(payload).digest()).decode() != digest:
            raise ValueError("Invalid npm archive")
        with tarfile.open(fileobj=BytesIO(payload), mode="r:gz") as archive:
            for member in archive:
                rel = Path(member.name).relative_to("package")
                if member.isfile() and ".." not in rel.parts and not rel.is_absolute():
                    path = Path("node_modules", name, rel)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.extractfile(member).read())


if __name__ == "__main__":
    install()
