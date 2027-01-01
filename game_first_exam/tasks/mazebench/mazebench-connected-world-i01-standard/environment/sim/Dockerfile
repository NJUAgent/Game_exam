FROM docker.io/library/node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3 AS node
RUN npm install --prefix /opt/vision --no-audit --no-fund --ignore-scripts playwright@1.63.0 \
    && PLAYWRIGHT_BROWSERS_PATH=/opt/chromium /opt/vision/node_modules/.bin/playwright install --only-shell chromium
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS source
ADD --checksum=sha256:348181f0a36e1ee4e610998a2faa02e160d06b8bb36e15c519d9cbd26ea263c1 https://codeload.github.com/mazebench/MazeBenchEngine/tar.gz/aad6806136751cd44843dd27245bc12d83842f20 /tmp/upstream.tar.gz
RUN mkdir /src && tar -xzf /tmp/upstream.tar.gz -C /src --strip-components=1

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS native
COPY --from=source /src/benchmarking/v1 /opt/mazebench/benchmarking/v1
COPY --from=source /src/benchmarking/storage /opt/mazebench/benchmarking/storage
COPY --from=source /src/engine/v1 /opt/mazebench/engine/v1
COPY --from=source /src/level-data/v2/main-world /opt/mazebench/level-data/v2/main-world
COPY --from=source /src/play/v1 /opt/mazebench/play/v1
COPY --from=source /src/render-ascii/v1 /opt/mazebench/render-ascii/v1
COPY --from=source /src/render/v1 /opt/mazebench/render/v1
COPY --from=source /src/LICENSE /opt/mazebench/LICENSE
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=source /src/benchmarking/vision /opt/mazebench/benchmarking/vision
COPY --from=source /src/render/vendor /opt/mazebench/render/vendor
COPY --from=node /opt/vision /opt/vision
COPY --from=node /opt/chromium /opt/chromium
ENV MAZEBENCH_PLAYWRIGHT_MODULE=/opt/vision/node_modules/playwright/index.mjs MAZEBENCH_CHROME_BIN=/opt/vision/chrome-headless-shell
RUN /opt/vision/node_modules/.bin/playwright install-deps chromium \
    && ln -s "$(find /opt/chromium -name chrome-headless-shell -type f)" "$MAZEBENCH_CHROME_BIN" \
    && test -x "$MAZEBENCH_CHROME_BIN" && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --no-deps numpy==1.26.4 pillow==10.4.0 imageio==2.37.0 imageio-ffmpeg==0.6.0 && pip check
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /repo

FROM native
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:mazebench-files-0.3.0@sha256:cd3e850c95c66c64836b43bd981517ee484e24cc9b516678a3f125b70b7943cf /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:mazebench-files-0.3.0@sha256:cd3e850c95c66c64836b43bd981517ee484e24cc9b516678a3f125b70b7943cf /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:mazebench-files-0.3.0@sha256:cd3e850c95c66c64836b43bd981517ee484e24cc9b516678a3f125b70b7943cf /bridge.mjs /srv/bridge.mjs
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
