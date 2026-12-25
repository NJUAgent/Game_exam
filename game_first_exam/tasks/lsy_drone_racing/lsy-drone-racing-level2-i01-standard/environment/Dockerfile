FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV JAX_PLATFORMS=cpu JAX_COMPILATION_CACHE_DIR=/tmp/jaxcache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.0.2@sha256:40129d05f4e7650032c5c5fd05645a3cd1f02bc778e450b4be4ff4753231dd0e /controller-requirements.txt /app/controller-requirements.txt
RUN --mount=type=cache,id=lsy-cp312,target=/wheels \
    (pip install --no-index --no-compile --find-links=/wheels --require-hashes --no-deps -r /app/controller-requirements.txt || \
     pip install --no-compile --only-binary=:all: --require-hashes --no-deps -r /app/controller-requirements.txt) && pip check
RUN --mount=type=cache,id=lsy-codex,target=/cli,sharing=locked \
    --mount=type=bind,source=install_codex.py,target=/install_codex.py \
    python /install_codex.py
ENV PATH=/opt/package/vendor/x86_64-unknown-linux-musl/bin:/opt/package/vendor/x86_64-unknown-linux-musl/codex-path:$PATH
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.0.2@sha256:40129d05f4e7650032c5c5fd05645a3cd1f02bc778e450b4be4ff4753231dd0e /public/ /usr/local/lib/python3.12/site-packages/
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.0.2@sha256:40129d05f4e7650032c5c5fd05645a3cd1f02bc778e450b4be4ff4753231dd0e /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV PYTHONPATH=/app
RUN mkdir -p /app/output/submission
WORKDIR /app
