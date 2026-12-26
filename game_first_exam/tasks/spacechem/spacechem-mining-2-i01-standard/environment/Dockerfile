FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN --mount=type=cache,id=spacechem-codex,target=/cli,sharing=locked python - <<'PYTHON'
import hashlib
from pathlib import Path
import shutil
import tarfile
import tempfile
from urllib.request import urlopen

url = 'https://registry.npmjs.org/@openai/codex/-/codex-0.167.1-linux-x64.tgz'
expected = '944cbabe58a2c599a30141bc0220c31963205c33e69b43b414dd5da6adaf957f'
archive = Path('/cli/codex.tgz')

def verified(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == expected

if not archive.is_file() or not verified(archive):
    archive.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as tmp:
        candidate = Path(tmp) / 'download'
        with urlopen(url, timeout=90) as source, candidate.open('wb') as target:
            shutil.copyfileobj(source, target)
        if not verified(candidate):
            raise ValueError('Invalid Codex CLI download')
        candidate.replace(archive)

with tarfile.open(archive) as package:
    package.extractall('/opt', filter='data')
PYTHON
ENV PATH=/opt/package/vendor/x86_64-unknown-linux-musl/bin:/opt/package/vendor/x86_64-unknown-linux-musl/codex-path:$PATH
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN mkdir -p /app/output
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /spacechem_client.py /app/spacechem_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /manual.md /app/manual.md
