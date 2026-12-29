FROM docker.io/library/node:22.23.2-bookworm-slim@sha256:43aeff40f4afc22e83f7589a2f37e111cff5ca84529571f1c8415bcc5fcc21b2 AS node-base
WORKDIR /deps
COPY --from=ghcr.io/mll-lab-nu/efe:holding-pattern-files-2.1.0@sha256:fb4f3fa36def5311ec0d63d53a6c895e784597e9df0de5eed37f616be834e42b /package.json /package-lock.json /deps/
RUN npm ci --ignore-scripts --omit=dev --no-audit --no-fund

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=node-base /usr/local/bin/node /usr/local/bin/node
COPY --from=node-base /deps/node_modules /srv/node_modules
ADD --checksum=sha256:051f6ed230d632756f3b5c41e455dcae1006fba144128f2b7fe865e83c9c4084 https://codeload.github.com/shawnzam/holding-pattern/tar.gz/f4d864ebfb7a9c9d701466ebdc889a9ebe5f59ad /tmp/holding-pattern.tar.gz
RUN mkdir -p /srv/native/js && tar -xzf /tmp/holding-pattern.tar.gz -C /srv/native --strip-components=1 --wildcards '*/LICENSE' '*/js/sim.js' '*/js/levels.js' '*/js/render.js' && rm /tmp/holding-pattern.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:holding-pattern-files-2.1.0@sha256:fb4f3fa36def5311ec0d63d53a6c895e784597e9df0de5eed37f616be834e42b /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:holding-pattern-files-2.1.0@sha256:fb4f3fa36def5311ec0d63d53a6c895e784597e9df0de5eed37f616be834e42b /adapter.py /instance_schema.py /engine.cjs /replay.html /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
