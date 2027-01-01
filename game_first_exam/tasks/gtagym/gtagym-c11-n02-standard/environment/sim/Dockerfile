FROM docker.io/library/node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3 AS node
WORKDIR /opt/gtagym
ADD --checksum=sha256:be8b213c7055ba25b6f0ce4fd582cf57cdf1f7fd4d2fe2dccdd10df1d29d546c https://codeload.github.com/ljbro/GTAGym/tar.gz/0d8f0fd7396caa4ccbbab9fe50ab382db717f773 /tmp/gtagym.tar.gz
RUN tar -xzf /tmp/gtagym.tar.gz --strip-components=1 && echo "f01980842f7095b1219954c77d48847f51f9b0aceec2c00f716514d67e22dd73  tasks/catalog.json" | sha256sum -c -
RUN npm ci --no-audit --no-fund && npm run build
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/chromium
RUN ./node_modules/.bin/playwright install chromium --only-shell

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS native
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources && apt-get -o Acquire::Retries=3 update && apt-get install -y --no-install-recommends \
    ffmpeg fonts-liberation fonts-noto-color-emoji libasound2 libatk-bridge2.0-0 libatk1.0-0 libatspi2.0-0 libcairo2 libcups2 libdbus-1-3 libdrm2 libgbm1 libglib2.0-0 libnspr4 libnss3 libpango-1.0-0 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 libegl1 libgles2 libgl1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --no-deps numpy==1.26.4 pillow==10.4.0 imageio==2.37.0 imageio-ffmpeg==0.6.0 && pip check
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /opt/gtagym /opt/gtagym
COPY --from=node /opt/chromium /opt/chromium
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/chromium PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /repo

FROM native
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:gtagym-files-0.4.0@sha256:6672ee1447ac3455adc239ad52dd1f09c32e187d3d2b1dac7c16efd5f24bdf8f /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:gtagym-files-0.4.0@sha256:6672ee1447ac3455adc239ad52dd1f09c32e187d3d2b1dac7c16efd5f24bdf8f /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:gtagym-files-0.4.0@sha256:6672ee1447ac3455adc239ad52dd1f09c32e187d3d2b1dac7c16efd5f24bdf8f /bridge.mjs /srv/bridge.mjs
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
