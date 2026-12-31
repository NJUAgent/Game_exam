"""Install a hash-checked official archive, without modifying engine sources."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


def install():
    source = json.loads(Path(__file__).with_name('SOURCE.json').read_text())
    data = Path(__file__).with_name(source['local_archive']).read_bytes()
    if hashlib.sha256(data).hexdigest() != source['sha256']:
        raise ValueError('upstream archive digest mismatch')
    with tempfile.TemporaryDirectory(prefix='nmmo21-build-') as directory:
        root = Path(directory)
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
            for member in archive.getmembers():
                if member.issym() or member.islnk() or not (root/member.name).resolve().is_relative_to(root.resolve()):
                    raise ValueError('unsafe source archive')
            archive.extractall(root)
        folder = next(root.glob('*/setup.py')).parent
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-build-isolation', '--no-deps', str(folder)], check=True)


if __name__ == '__main__':
    install()
