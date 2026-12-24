FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v22.23.4-linux-x64/bin:$PATH
RUN pip install --no-cache-dir Pillow==11.3.0 imageio-ffmpeg==0.6.0 quickjs==1.19.4
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:driftline-files-1.1.1@sha256:7173aeb19a8bf1d92b9a893cc3a66668cb84b71ebb35dce7ce4c505868837300 /native/ /srv/native/
COPY --from=ghcr.io/mll-lab-nu/efe:driftline-files-1.1.1@sha256:7173aeb19a8bf1d92b9a893cc3a66668cb84b71ebb35dce7ce4c505868837300 /LICENSE /adapter.py /engine.mjs /instance_schema.py /metric_rules.py /player.html /practice.py /program.py /progress.py /race.py /replay.py /resolve.mjs /sandbox.py /scene.js /vision.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
RUN mkdir -m 700 /data
