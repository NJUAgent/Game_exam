FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN --mount=type=cache,id=spacechem-codex,target=/cli python -c "import urllib.request as u,hashlib,pathlib,tarfile; p=pathlib.Path('/cli/codex.tgz'); p.exists() or u.urlretrieve('https://registry.npmjs.org/@openai/codex/-/codex-0.167.1-linux-x64.tgz',p); assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='944cbabe58a2c599a30141bc0220c31963205c33e69b43b414dd5da6adaf957f'; tarfile.open(p).extractall('/opt',filter='data')"
ENV PATH=/opt/package/vendor/x86_64-unknown-linux-musl/bin:/opt/package/vendor/x86_64-unknown-linux-musl/codex-path:$PATH
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN mkdir -p /app/output
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /spacechem_client.py /app/spacechem_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /manual.md /app/manual.md
