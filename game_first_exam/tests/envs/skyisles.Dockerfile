# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/skyisles/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/skyisles/UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY game_first_exam/benchmarks/skyisles/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/skyisles/engine.mjs /srv/engine.mjs
COPY game_first_exam/benchmarks/skyisles/install_three.py /srv/install_three.py
COPY game_first_exam/benchmarks/skyisles/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/skyisles/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/skyisles/native.mjs /srv/native.mjs
COPY game_first_exam/benchmarks/skyisles/spectator.py /srv/spectator.py
RUN python /srv/install_three.py /srv
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
