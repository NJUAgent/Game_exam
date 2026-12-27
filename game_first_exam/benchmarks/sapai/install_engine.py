"""Fetch immutable engine assets during image construction only."""
from hashlib import sha256
from pathlib import Path
import tarfile
import tempfile
import time
import urllib.request


def fetch(url, target, digest):
    dest = Path(target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                data = response.read()
            if sha256(data).hexdigest() != digest:
                raise ValueError(f'checksum mismatch for {url}')
            dest.write_bytes(data)
            return
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def source(repo, commit, target, digest):
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp, 'source.tar.gz')
        fetch(f'https://codeload.github.com/{repo}/tar.gz/{commit}', archive, digest)
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter='data')
        Path(tmp, repo.split('/')[-1] + '-' + commit).rename(target)


# The upstream packages declare incompatible floating training dependencies.
# Import their pinned source directly and install the runtime-only lockfile.
commit = 'e4c2496ded1f4f79cba1de9d10f2e7aaea11829a'
source('manny405/sapai', commit, '/srv/sapai',
       'abe329a103087c846695b11e92714f425ba83d0f13d684b1ad151099e37fe7c9')
source('alexdriedger/sapai-gym', '8d7e317e3bdced94ac95f169895a9b0f9bb18494', '/srv/sapai-gym',
       '865c0e199386a05c2b5632ba9f2591b1f2cbbd7ef36a7c084be78167f19d1874')
Path('/srv/sapai_commit.txt').write_text(commit)
