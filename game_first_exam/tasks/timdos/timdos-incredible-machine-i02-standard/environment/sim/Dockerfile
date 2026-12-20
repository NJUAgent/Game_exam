FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

ARG APT_MIRROR="mirrors.tuna.tsinghua.edu.cn"
RUN if [ -n "$APT_MIRROR" ]; then sed -i "s|deb.debian.org|$APT_MIRROR|g" /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list 2>/dev/null || true; fi \
    && apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/mll-lab-nu/efe:timdos-files-1.0.1@sha256:9d6fc4d65e9ae1500e6b5d933e7bc12fe0f8f36c19e390d6b18cbf58ef190471 /requirements.txt /srv/requirements.txt
ARG PIP_INDEX_URL="https://pypi.tuna.tsinghua.edu.cn/simple"
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}}
ARG PLAYWRIGHT_DOWNLOAD_HOST="https://npmmirror.com/mirrors/playwright"
RUN PLAYWRIGHT_DOWNLOAD_HOST="${PLAYWRIGHT_DOWNLOAD_HOST}" python3 -m playwright install --with-deps chromium

# js-dos runtime (emulators included) served from the simulator, not a CDN.
RUN mkdir -p /srv/vendor/js-dos/emulators && cd /tmp     && curl -fsSL -o js-dos.tgz https://registry.npmmirror.com/js-dos/-/js-dos-8.3.14.tgz     && tar -xzf js-dos.tgz     && cp package/dist/js-dos.js package/dist/js-dos.css /srv/vendor/js-dos/     && cp package/dist/emulators/emulators.js package/dist/emulators/wdosbox.js           package/dist/emulators/wdosbox.wasm package/dist/emulators/wdosbox-x.js           package/dist/emulators/wdosbox-x.wasm package/dist/emulators/wlibzip.js           package/dist/emulators/wlibzip.wasm /srv/vendor/js-dos/emulators/     && rm -rf /tmp/package /tmp/js-dos.tgz

# The source bundle remains external to the repository.
RUN curl --http1.1 --retry 3 --retry-all-errors --connect-timeout 15 --max-time 240 -fsSL -o /srv/game.jsdos https://cdn.dos.zone/custom/dos/incredible-machine.jsdos && echo '86dae3143a75f0157eb641f900762b3e54d2f744f1deed5b194a736ed3e91084  /srv/game.jsdos' | sha256sum -c -

COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:timdos-files-1.0.1@sha256:9d6fc4d65e9ae1500e6b5d933e7bc12fe0f8f36c19e390d6b18cbf58ef190471 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:timdos-files-1.0.1@sha256:9d6fc4d65e9ae1500e6b5d933e7bc12fe0f8f36c19e390d6b18cbf58ef190471 /instance_schema.py /srv/instance_schema.py
# Keep the evidence recorder within the existing 128-process simulator limit.
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN ff="$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" \
    && ln -s "$ff" /srv/ffmpeg-native \
    && printf '%s\n' '#!/bin/bash' \
      'if [[ "${!#}" == *.mp4 ]]; then' \
      '    exec /srv/ffmpeg-native -cpucount 1 -filter_threads 1 "${@:1:$#-1}" -threads 1 "${!#}"' \
      'fi' \
      'exec /srv/ffmpeg-native "$@"' > /srv/ffmpeg-serial \
    && chmod 755 /srv/ffmpeg-serial
ENV IMAGEIO_FFMPEG_EXE=/srv/ffmpeg-serial
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
