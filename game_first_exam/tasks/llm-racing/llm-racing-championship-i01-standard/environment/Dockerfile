FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v22.23.4-linux-x64/bin:$PATH
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /kit/ /app/kit/
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/kit/service_connection.py
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /tracks/monaco.json /tracks/silverstone.json /tracks/portimao.json /app/kit/tracks/
RUN mkdir -p /app/output && cp /app/kit/baseline-driver.js /app/output/driver.js
WORKDIR /app
