FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v22.23.4-linux-x64/bin:$PATH
RUN pip install --no-cache-dir Pillow==11.3.0 imageio-ffmpeg==0.6.0 quickjs==1.19.4
RUN pip install --no-cache-dir playwright==1.66.0
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && python -m playwright install-deps chromium && rm -rf /var/lib/apt/lists/*
RUN python -m playwright install --only-shell chromium
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:driftline-files-1.2.0@sha256:331aff997802792bc5dfb505441255d39562daa8be59b71a211361b1a75e1978 /native/ /srv/native/
COPY --from=ghcr.io/mll-lab-nu/efe:driftline-files-1.2.0@sha256:331aff997802792bc5dfb505441255d39562daa8be59b71a211361b1a75e1978 /LICENSE /adapter.py /engine.mjs /instance_schema.py /metric_rules.py /native_screen.py /screen.zip /player.html /practice.py /program.py /progress.py /race.py /replay.py /resolve.mjs /sandbox.py /scene.js /vision.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
RUN mkdir -m 700 /data
