FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v22.23.4-linux-x64/bin:$PATH
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.0.3@sha256:1cf3e408a41bce58602d2a7d23de6068a02b89a8eef8c1b2cecb9b5216db0ad2 /package.json /package-lock.json /srv/racing/
WORKDIR /srv/racing
RUN npm ci --no-audit --no-fund
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.0.3@sha256:1cf3e408a41bce58602d2a7d23de6068a02b89a8eef8c1b2cecb9b5216db0ad2 /native/ /srv/racing/native/
RUN node native/build.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.0.3@sha256:1cf3e408a41bce58602d2a7d23de6068a02b89a8eef8c1b2cecb9b5216db0ad2 /tracks/monaco.json /tracks/silverstone.json /tracks/portimao.json /srv/racing/tracks/
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.0.3@sha256:1cf3e408a41bce58602d2a7d23de6068a02b89a8eef8c1b2cecb9b5216db0ad2 /adapter.py /practice.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data
