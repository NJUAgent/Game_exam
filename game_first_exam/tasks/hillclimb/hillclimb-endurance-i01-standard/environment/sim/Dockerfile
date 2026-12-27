# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.2@sha256:9f1ac438609c332911729040c73d73ede2aa535ffb250ec7cd1ed7229a0e0c11 /requirements.txt /srv/requirements.txt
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
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.2@sha256:9f1ac438609c332911729040c73d73ede2aa535ffb250ec7cd1ed7229a0e0c11 /runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.2@sha256:9f1ac438609c332911729040c73d73ede2aa535ffb250ec7cd1ed7229a0e0c11 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.2@sha256:9f1ac438609c332911729040c73d73ede2aa535ffb250ec7cd1ed7229a0e0c11 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:hillclimb-files-0.1.2@sha256:9f1ac438609c332911729040c73d73ede2aa535ffb250ec7cd1ed7229a0e0c11 /metric_rules.py /srv/metric_rules.py
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
