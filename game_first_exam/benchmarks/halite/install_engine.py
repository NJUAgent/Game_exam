"""Install the upstream interpreter and its runtime without unrelated game packages."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from urllib.request import urlopen

REV = "5a4a7282b5d49fca7eb72efac00aa3781ec780ec"
FILES = {
    "agent.py": "0ac7baf1212b4ce1eabae3cc1cbb55c98effef5e0d0485522a8be87097c39a4f",
    "core.py": "0922c4599a1b6e0d8c3dadf06ae5297f98138d859d686f00daee6f36e6d45d0e",
    "envs/halite/halite.json": "29f97303234847a80147a23d7ab25210211bd55dd01b9a667a8c869a365cc749",
    "envs/halite/halite.py": "358c94fb511dc45526bdb00d9f8549b8926dc8c59885962f266308887fcb0a2d",
    "envs/halite/helpers.py": "44f1ddf90d9de459c7a1472fc840a6fe425219484bf632a1d569b9814c9c5224",
    "errors.py": "957836cef36d5a37f02f53c62081435e24cc08d67be832989e3a01ef2347c4a8",
    "helpers.py": "131e30de2be082120d3ccf9f808012bed8c9ec1fbaed614b300475b3a1b3dbc0",
    "schemas.json": "cc6ccbca1a8f747e90434778f12acfe4b29bbeea69aeb5af81f4017ab2ea9a1c",
    "status_codes.json": "e9af07b92fd5b61f795b47f67e8bf6d502dd45f03729b8b352f8ca989858b417",
    "utils.py": "537b627b11784d424147ef57ebb0369b039bf83c9f891e81f10486b1f552334b"
}
ROOT = Path(sys.argv[1]) / "kaggle_environments"


def fetch(name):
    url = f"https://raw.githubusercontent.com/Kaggle/kaggle-environments/{REV}/kaggle_environments/{name}"
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != FILES[name]:
        raise ValueError(f"Unexpected Kaggle source: {name}")
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, FILES))
    (ROOT / "__init__.py").write_text(f'__version__ = "{REV}"\n')
