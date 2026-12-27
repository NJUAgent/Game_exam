FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY game_first_exam/tests/envs/locks/timdos.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps -r /requirements.txt
RUN python -m playwright install --with-deps chromium
RUN pip check

WORKDIR /repo

# js-dos runtime (emulators included) served from the simulator, not a CDN.
RUN mkdir -p /srv/vendor/js-dos/emulators && cd /tmp     && curl -fsSL -o js-dos.tgz https://registry.npmmirror.com/js-dos/-/js-dos-8.3.14.tgz     && tar -xzf js-dos.tgz     && cp package/dist/js-dos.js package/dist/js-dos.css /srv/vendor/js-dos/     && cp package/dist/emulators/emulators.js package/dist/emulators/wdosbox.js           package/dist/emulators/wdosbox.wasm package/dist/emulators/wdosbox-x.js           package/dist/emulators/wdosbox-x.wasm package/dist/emulators/wlibzip.js           package/dist/emulators/wlibzip.wasm /srv/vendor/js-dos/emulators/     && rm -rf /tmp/package /tmp/js-dos.tgz

# The source bundle remains external to the repository.
RUN curl --http1.1 --retry 3 --retry-all-errors --connect-timeout 15 --max-time 240 -fsSL -o /srv/game.jsdos https://cdn.dos.zone/custom/dos/incredible-machine.jsdos && echo '86dae3143a75f0157eb641f900762b3e54d2f744f1deed5b194a736ed3e91084  /srv/game.jsdos' | sha256sum -c -
ENV TIMDOS_ASSETS=/srv
