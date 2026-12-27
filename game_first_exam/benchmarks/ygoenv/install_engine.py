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
        Path(tmp, repo.split('/')[-1] + '-' + commit.removeprefix('v')).rename(target)


commit = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'
root = Path('/srv/ygo-agent')


def install():
    source('sbl1996/ygo-agent', commit, root,
           '3ec2ca5bf6662822fa2746873719c0020abbe23fdb0a1ebcbebbfa779f3cd307')
    source('mycard/ygopro-scripts', '8e7fde9', '/srv/script',
           'a74cd581018dda21605d548fe5de395042fa3c1a17df3de18a36b41931770e12')
    (root / 'scripts/script').symlink_to('/srv/script')
    release = 'https://github.com/sbl1996/ygo-agent/releases/download/v0.1/'
    fetch(release + '0546_22750M.flax_model', root / 'checkpoints/0546_22750M.flax_model',
          '48e4d3bde222839685696fa087f808c5549d23fd3c99df8222b5aeaee43edfd6')
    database = ('https://raw.githubusercontent.com/mycard/ygopro-database/'
                '7b1874301fc1aa52bd60585589f771e372ff52cc/locales/en-US/')
    fetch(database + 'cards.cdb', root / 'assets/locale/en/cards.cdb',
          '4c5de5831fade7601d55092dec594d5aab220b4321bf9dddbc3707a45df4000d')
    fetch(database + 'strings.conf', root / 'assets/locale/en/strings.conf',
          'dd4a789566c88ab47a2a2f124fff78adac5382a36e6d87eaaac70d8414ecb9b9')
    Path('/srv/ygo_commit.txt').write_text(commit)
