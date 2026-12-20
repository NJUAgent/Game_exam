# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.1@sha256:ce234188c3d00d5c30d756f424ffb99d4128ff40f4d7d45dd10b9edeeda728e5 /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN if [ $(uname -m) = aarch64 ]; then apt-get update && apt-get install -y --no-install-recommends build-essential swig && rm -rf /var/lib/apt/lists/*; fi
ARG PIP_INDEX_URL=https://pypi.org/simple
# SWIG generates Box2D.py after the wheel has collected its Python modules.
RUN if [ "$(uname -m)" = aarch64 ]; then \
        mkdir /tmp/box2d-build && \
        TMPDIR=/tmp/box2d-build pip install --timeout 90 --no-clean --no-cache-dir -r /srv/requirements.txt && \
        cp /tmp/box2d-build/pip-install-*/box2d_*/library/Box2D/Box2D.py "$(python -c 'import sysconfig; print(sysconfig.get_path("platlib"))')/Box2D/" && \
        rm -rf /tmp/box2d-build; \
    else pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt; fi
RUN python -c "import Box2D"
RUN pip install noise==1.2.2
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.1@sha256:ce234188c3d00d5c30d756f424ffb99d4128ff40f4d7d45dd10b9edeeda728e5 /runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.1@sha256:ce234188c3d00d5c30d756f424ffb99d4128ff40f4d7d45dd10b9edeeda728e5 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.1@sha256:ce234188c3d00d5c30d756f424ffb99d4128ff40f4d7d45dd10b9edeeda728e5 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.1@sha256:ce234188c3d00d5c30d756f424ffb99d4128ff40f4d7d45dd10b9edeeda728e5 /metric_rules.py /srv/metric_rules.py
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
