"""Install the pinned Codex CLI, reusing only a verified BuildKit cache entry."""
import hashlib
from pathlib import Path
import tarfile
import tempfile
from urllib.request import urlretrieve

URL = "https://registry.npmjs.org/@openai/codex/-/codex-0.167.1-linux-x64.tgz"
SHA256 = "944cbabe58a2c599a30141bc0220c31963205c33e69b43b414dd5da6adaf957f"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ensure_archive(path, url, expected):
    if path.is_file() and sha256(path) == expected:
        return
    path.unlink(missing_ok=True)
    # Keep the temporary download on the cache filesystem for an atomic rename.
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        download = Path(directory) / path.name
        urlretrieve(url, download)
        if sha256(download) != expected:
            raise ValueError("Codex CLI archive SHA-256 mismatch")
        download.replace(path)


if __name__ == "__main__":
    archive = Path("/cli/codex.tgz")
    ensure_archive(archive, URL, SHA256)
    with tarfile.open(archive) as package:
        package.extractall("/opt", filter="data")
