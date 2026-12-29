"""Install the executable-only subset of the pinned Linux x86-64 npm package."""

import base64
import hashlib
import io
import tarfile
from pathlib import Path
from urllib.request import urlopen


URL = 'https://registry.npmjs.org/@openai/codex/-/codex-0.167.1-linux-x64.tgz'
INTEGRITY = 'qZteglyvMCj1QVymMyPyKdtw38HaXCv5gvw8WN+N0+JJstu3k/d8xiYj9ciL7OwFLhcujgP8bCGJgaREeqrHkw=='
PREFIX = 'package/vendor/x86_64-unknown-linux-musl/'
FILES = {
    'bin/codex': 'codex',
    'codex-resources/bwrap': 'bwrap',
    'codex-path/rg': 'rg',
}


with urlopen(URL, timeout=45) as stream:
    archive = stream.read()
if hashlib.sha512(archive).digest() != base64.b64decode(INTEGRITY):
    raise SystemExit('Codex artifact checksum mismatch')

output = Path('/codex-runtime')
output.mkdir()
with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as bundle:
    for member, name in FILES.items():
        entry = bundle.getmember(PREFIX + member)
        if not entry.isfile():
            raise SystemExit('Unexpected Codex artifact entry')
        with bundle.extractfile(entry) as stream:
            executable = output / name
            executable.write_bytes(stream.read())
            executable.chmod(0o755)
