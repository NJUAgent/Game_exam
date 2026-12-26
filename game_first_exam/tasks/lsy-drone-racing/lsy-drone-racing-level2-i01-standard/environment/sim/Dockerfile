FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4
ENV JAX_PLATFORMS=cpu JAX_COMPILATION_CACHE_DIR=/tmp/jaxcache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.0@sha256:349cedd18bf80436a1ee5992fad8713ff7b7eff215abb697ff1e1983dd15473b /requirements.txt /requirements.txt
RUN --mount=type=cache,id=lsy-cp312,target=/wheels \
    (pip install --no-index --no-compile --find-links=/wheels --require-hashes --no-deps -r /requirements.txt || \
     pip install --no-compile --only-binary=:all: --require-hashes --no-deps -r /requirements.txt) && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.0@sha256:349cedd18bf80436a1ee5992fad8713ff7b7eff215abb697ff1e1983dd15473b /native/ /srv/native/
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.0@sha256:349cedd18bf80436a1ee5992fad8713ff7b7eff215abb697ff1e1983dd15473b /adapter.py /practice.py /level0.toml /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data
WORKDIR /srv
