FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4
ENV JAX_PLATFORMS=cpu JAX_COMPILATION_CACHE_DIR=/tmp/jaxcache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY game_first_exam/benchmarks/lsy_drone_racing/requirements.txt /requirements.txt
RUN --mount=type=cache,id=lsy-cp312,target=/wheels \
    (pip install --no-index --no-compile --find-links=/wheels --require-hashes --no-deps -r /requirements.txt || \
     pip install --no-compile --only-binary=:all: --require-hashes --no-deps -r /requirements.txt) && pip check
COPY game_first_exam/benchmarks/lsy_drone_racing/public/ /usr/local/lib/python3.12/site-packages/
RUN mkdir -p /opt/runner/entry /opt/runner/usr/local/lib/python3.12/site-packages /opt/runner/lib && \
    cp -a /lib/x86_64-linux-gnu /opt/runner/lib/ && \
    cp -a /usr/local/lib/libpython* /opt/runner/usr/local/lib/ && \
    cd /usr/local/lib/python3.12 && \
    for f in *; do if [ "$f" != site-packages ]; then cp -a "$f" /opt/runner/usr/local/lib/python3.12/; fi; done && \
    cd site-packages && cp -a numpy numpy.libs scipy scipy.libs lsy_drone_racing /opt/runner/usr/local/lib/python3.12/site-packages/
WORKDIR /repo
