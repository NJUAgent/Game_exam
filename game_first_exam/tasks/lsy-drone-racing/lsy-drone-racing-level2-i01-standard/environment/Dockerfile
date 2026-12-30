FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4
ENV JAX_PLATFORMS=cpu JAX_COMPILATION_CACHE_DIR=/tmp/jaxcache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /controller-requirements.txt /app/controller-requirements.txt
RUN --mount=type=cache,id=lsy-cp312,target=/wheels \
    (pip install --no-index --no-compile --find-links=/wheels --require-hashes --no-deps -r /app/controller-requirements.txt || \
     pip install --no-compile --only-binary=:all: --require-hashes --no-deps -r /app/controller-requirements.txt) && pip check
RUN --mount=type=cache,id=lsy-codex,target=/cli,sharing=locked \
    --mount=type=bind,source=install_codex.py,target=/install_codex.py \
    python /install_codex.py
ENV PATH=/opt/package/vendor/x86_64-unknown-linux-musl/bin:/opt/package/vendor/x86_64-unknown-linux-musl/codex-path:$PATH
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /public/ /usr/local/lib/python3.12/site-packages/
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV PYTHONPATH=/app
RUN mkdir -p /app/output/submission
WORKDIR /app
