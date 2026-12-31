FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONHASHSEED=0 JAX_PLATFORMS=cpu MPLBACKEND=Agg MPLCONFIGDIR=/tmp/matplotlib OMP_NUM_THREADS=2
RUN apt-get update && apt-get install -y --no-install-recommends bash libstdc++6 && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/puzzlejax/requirements-cpu.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt
WORKDIR /repo
