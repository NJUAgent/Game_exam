# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/hillclimb/requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
# noise builds from C on both platforms. ARM also builds Box2D from source.
RUN packages="gcc libc6-dev" && \
    if [ "$(uname -m)" = aarch64 ]; then packages="build-essential swig"; fi && \
    apt-get update && apt-get install -y --no-install-recommends $packages && \
    rm -rf /var/lib/apt/lists/*
ARG PIP_INDEX_URL=https://pypi.org/simple
# SWIG generates Box2D.py after the wheel has collected its Python modules.
RUN if [ "$(uname -m)" = aarch64 ]; then \
        mkdir /tmp/box2d-build && \
        TMPDIR=/tmp/box2d-build pip install --timeout 90 --no-clean --no-cache-dir -r /srv/requirements.txt && \
        cp /tmp/box2d-build/pip-install-*/box2d_*/library/Box2D/Box2D.py "$(python -c 'import sysconfig; print(sysconfig.get_path("platlib"))')/Box2D/" && \
        rm -rf /tmp/box2d-build; \
    else pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt; fi
RUN python -c "import Box2D"
# Use the same rounding for terrain generation on ARM and x86.
RUN CFLAGS="-O3 -ffp-contract=off" pip install --no-cache-dir --no-binary=noise noise==1.2.2 && \
    python -c "import noise"
COPY game_first_exam/benchmarks/hillclimb/runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py
COPY game_first_exam/benchmarks/hillclimb/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/hillclimb/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/hillclimb/metric_rules.py /srv/metric_rules.py
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
