FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

ARG APT_MIRROR=""
RUN if [ -n "$APT_MIRROR" ]; then sed -i "s|deb.debian.org|$APT_MIRROR|g" /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list 2>/dev/null || true; fi \
    && apt-get update && apt-get install -y --no-install-recommends nodejs npm git ca-certificates libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY game_first_exam/tests/envs/locks/gamedojo.txt /srv/requirements.txt
ARG PIP_INDEX_URL="https://pypi.org/simple"
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}} \
    && pip install --no-cache-dir ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}} huggingface_hub==1.30.0
RUN pip check && python3 -m playwright install --with-deps chromium

# Same engine commit, web bundle and game directories as the simulator.
ARG GAMEDOJO_COMMIT=034aa9602a7ace355079f051b10ad8941ff1ac54
ARG GAMEDOJO_BUNDLE_REVISION=f6e5d7408cd9352fcf8bd43afc2a638b58212e16
ARG HF_ENDPOINT="https://huggingface.co"
RUN git clone --filter=blob:none https://github.com/THUSI-Lab/GameDojo.git /opt/gamedojo \
    && cd /opt/gamedojo && git checkout $GAMEDOJO_COMMIT \
    && HF_ENDPOINT="${HF_ENDPOINT}" HF_HUB_DOWNLOAD_TIMEOUT=60 python3 -c "from huggingface_hub import snapshot_download; snapshot_download('THUSI-Lab/GameDojo', repo_type='dataset', revision='$GAMEDOJO_BUNDLE_REVISION', allow_patterns=['environments/games/web/games/hollowknight_remake/**', 'environments/games/web/games/kirby_remake/**', 'environments/games/web/games/terraria_remake/**', 'environments/games/web/engine/**', 'environments/games/web/tools/**', 'environments/games/web/index.html', 'environments/games/prototype/bossbench/*.py'], local_dir='/opt/gamedojo')"
ENV PYTHONPATH=/opt/gamedojo/environments/games/prototype

WORKDIR /repo
