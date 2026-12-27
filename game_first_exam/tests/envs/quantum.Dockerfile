# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/quantum/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/quantum/UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY game_first_exam/benchmarks/quantum/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/quantum/boards.json /srv/boards.json
COPY game_first_exam/benchmarks/quantum/collections.mjs /srv/collections.mjs
COPY game_first_exam/benchmarks/quantum/const.mjs /srv/const.mjs
COPY game_first_exam/benchmarks/quantum/direction.mjs /srv/direction.mjs
COPY game_first_exam/benchmarks/quantum/engine.mjs /srv/engine.mjs
COPY game_first_exam/benchmarks/quantum/full.mjs /srv/full.mjs
COPY game_first_exam/benchmarks/quantum/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/quantum/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/quantum/polarization.mjs /srv/polarization.mjs
COPY game_first_exam/benchmarks/quantum/print.mjs /srv/print.mjs
COPY game_first_exam/benchmarks/quantum/simulation.mjs /srv/simulation.mjs
COPY game_first_exam/benchmarks/quantum/spectator.py /srv/spectator.py
COPY game_first_exam/benchmarks/quantum/tensor.mjs /srv/tensor.mjs
COPY game_first_exam/benchmarks/quantum/winning_status.mjs /srv/winning_status.mjs
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
