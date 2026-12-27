from base64 import b64encode
from hashlib import sha256, sha512
from io import BytesIO
import platform
import tarfile
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://play.js13kgames.com/sails/"
DIGEST = "4d42f134e7478a1e841bbcb792f3fc2d91f647741775e0983ec036c57e34813d"


# The release uses the worker Canvas API. Keep both the binding and the
# platform binary at a verified version, with no runtime downloads.
CANVAS_VERSION = "0.1.80"
INTEGRITY = {
    "canvas-darwin-arm64": "O64APRTXRUiAz0P8gErkfEr3lipLJgM6pjATwavZ22ebhjYl/SUbpgM0xcWPQBNMP1n29afAC/Us5PX1vg+JNQ==",
    "canvas-linux-arm64-gnu": "qwA63t8A86bnxhuA/GwOkK3jvb+XTQaTiVML0vAWoHyoZYTjNs7BzoOONDgTnNtr8/yHrq64XXzUoLqDzU+Uuw==",
    "canvas-linux-x64-gnu": "BeXAmhKg1kX3UCrJsYbdQd3hIMDH/K6HnP/pG2LuITaXhXBiNdh//TVVVVCBbJzVQaV5gK/4ZOCMrQW9mvuTqA==",
    "canvas": "DxuT1ClnIPts1kQx8FBmkk4BQDTfI5kIzywAaMjQSXfNnra5UFU9PwurXrl+Je3bJ6BGsp/zmshVVFbCmyI+ww=="
}


def install_canvas(root):
    system = platform.system().lower()
    machine = {"aarch64": "arm64", "x86_64": "x64"}.get(platform.machine(), platform.machine())
    suffix = "-gnu" if system == "linux" else ""
    for package in ("canvas", f"canvas-{system}-{machine}{suffix}"):
        digest = INTEGRITY[package]
        url = f"https://registry.npmjs.org/@napi-rs/{package}/-/{package}-{CANVAS_VERSION}.tgz"
        with urlopen(url, timeout=90) as response:
            data = response.read()
        if b64encode(sha512(data).digest()).decode() != digest:
            raise ValueError(f"Unexpected Canvas package: {package}")
        target = root / "node_modules" / "@napi-rs" / package
        target.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
            for entry in archive:
                path = Path(entry.name)
                if entry.isfile() and path.parent == Path("package"):
                    (target / path.name).write_bytes(archive.extractfile(entry).read())


def validate(root):
    page = root / "page.html"
    if sha256(page.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected upstream release")
    return page


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    with urlopen(Request(URL, headers={"User-Agent": "GameExam/1.0 (+https://github.com/LAMDA-NeSy/Game_exam)"}), timeout=60) as response:
        (root / "page.html").write_bytes(response.read())
    validate(root)
    install_canvas(root)
