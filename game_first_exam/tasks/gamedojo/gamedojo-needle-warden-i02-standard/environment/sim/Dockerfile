FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

ARG APT_MIRROR="mirrors.tuna.tsinghua.edu.cn"
RUN if [ -n "$APT_MIRROR" ]; then sed -i "s|deb.debian.org|$APT_MIRROR|g" /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list 2>/dev/null || true; fi \
    && apt-get update && apt-get install -y --no-install-recommends nodejs npm git ca-certificates libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/mll-lab-nu/efe:gamedojo-files-0.2.0@sha256:07eb624462c5c57b795797ecbc3f4b0c6e8f9af6381a19f6cc9c9c8cab3c87d2 /requirements.txt /srv/requirements.txt
ARG PIP_INDEX_URL="https://pypi.tuna.tsinghua.edu.cn/simple"
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}} \
    && pip install --no-cache-dir ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}} huggingface_hub==1.30.0
ARG PLAYWRIGHT_DOWNLOAD_HOST="https://npmmirror.com/mirrors/playwright"
RUN PLAYWRIGHT_DOWNLOAD_HOST="${PLAYWRIGHT_DOWNLOAD_HOST}" python3 -m playwright install --with-deps chromium

# Engine bundle from pinned sources; see benchmarks/gamedojo/README.md (not yet a files-only image).
ARG GAMEDOJO_COMMIT=034aa9602a7ace355079f051b10ad8941ff1ac54
ARG GAMEDOJO_BUNDLE_REVISION=f6e5d7408cd9352fcf8bd43afc2a638b58212e16
ARG HF_ENDPOINT="https://hf-mirror.com"
RUN git clone --filter=blob:none https://github.com/THUSI-Lab/GameDojo.git /opt/gamedojo \
    && cd /opt/gamedojo && git checkout $GAMEDOJO_COMMIT \
    && HF_ENDPOINT="${HF_ENDPOINT}" HF_HUB_DOWNLOAD_TIMEOUT=60 python3 -c "from huggingface_hub import snapshot_download; snapshot_download('THUSI-Lab/GameDojo', repo_type='dataset', revision='$GAMEDOJO_BUNDLE_REVISION', allow_patterns=['environments/games/web/games/hollowknight_remake/**', 'environments/games/web/games/kirby_remake/**', 'environments/games/web/games/terraria_remake/**', 'environments/games/web/engine/**', 'environments/games/web/tools/**', 'environments/games/web/index.html', 'environments/games/prototype/bossbench/*.py'], local_dir='/opt/gamedojo')"
ENV PYTHONPATH=/opt/gamedojo/environments/games/prototype

COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:gamedojo-files-0.2.0@sha256:07eb624462c5c57b795797ecbc3f4b0c6e8f9af6381a19f6cc9c9c8cab3c87d2 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:gamedojo-files-0.2.0@sha256:07eb624462c5c57b795797ecbc3f4b0c6e8f9af6381a19f6cc9c9c8cab3c87d2 /instance_schema.py /srv/instance_schema.py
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
