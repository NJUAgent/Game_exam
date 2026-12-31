"""Build pinned upstream sources; no engine patches or dependency resolver changes."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile


def download(source):
    local = source.get('local_archive')
    if local:
        if Path(local).name != local:
            raise ValueError('local archive must be a bundled sibling file')
        data = Path(__file__).with_name(local).read_bytes()
    else:
        with urllib.request.urlopen(source['archive'], timeout=120) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != source['sha256']:
        raise ValueError('upstream archive digest mismatch')
    return data


def install():
    source = json.loads(Path(__file__).with_name('SOURCE.json').read_text())
    with tempfile.TemporaryDirectory(prefix='nmmo-build-') as directory:
        root = Path(directory)
        noise = root / 'noise'
        noise.mkdir()
        with zipfile.ZipFile(io.BytesIO(download(source['vec_noise']))) as archive:
            for name in archive.namelist():
                if not (noise / name).resolve().is_relative_to(noise.resolve()):
                    raise ValueError('unsafe zip path')
            archive.extractall(noise)
        folder = next(noise.glob('*/setup.py')).parent
        wrapper = ("import builtins,runpy,sys;sys.argv=['setup.py','bdist_wheel'];"
                   "runpy.run_path('setup.py',init_globals={'__builtins__':builtins},run_name='__main__')")
        subprocess.run([sys.executable, '-c', wrapper], cwd=folder, check=True)
        wheel = next((folder / 'dist').glob('*.whl'))
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-deps', str(wheel)], check=True)
        engine = root / 'engine'
        engine.mkdir()
        with tarfile.open(fileobj=io.BytesIO(download(source)), mode='r:gz') as archive:
            for member in archive.getmembers():
                if member.issym() or member.islnk() or not (engine / member.name).resolve().is_relative_to(engine.resolve()):
                    raise ValueError('unsafe source archive')
            archive.extractall(engine)
        folder = next(engine.glob('*/setup.py')).parent
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-build-isolation', '--no-deps', str(folder)], check=True)


if __name__ == '__main__':
    install()
