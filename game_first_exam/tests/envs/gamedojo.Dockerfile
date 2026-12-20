FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs npm git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY game_first_exam/tests/envs/locks/gamedojo.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps -r /requirements.txt
RUN pip check
RUN python -m playwright install chromium

# bossbench source + web game bundle. Pin both when freezing tasks; the bundle revision
# here matches download_environments.py. The GitHub checkout is shallow for CI only.
ARG GAMEDOJO_BUNDLE_REVISION=f6e5d7408cd9352fcf8bd43afc2a638b58212e16
RUN git clone --depth 1 https://github.com/THUSI-Lab/GameDojo.git /opt/gamedojo \
    && python -c "from huggingface_hub import snapshot_download; snapshot_download('THUSI-Lab/GameDojo', repo_type='dataset', revision='$GAMEDOJO_BUNDLE_REVISION', allow_patterns=['environments/games/web/**'], local_dir='/opt/gamedojo')"
ENV PYTHONPATH=/opt/gamedojo/environments/games/prototype

WORKDIR /repo
