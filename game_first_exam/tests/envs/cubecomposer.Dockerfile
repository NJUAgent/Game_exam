# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/cubecomposer/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/cubecomposer/UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY game_first_exam/benchmarks/cubecomposer/actions.json /srv/actions.json
COPY game_first_exam/benchmarks/cubecomposer/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/cubecomposer/engine.cjs /srv/engine.cjs
COPY game_first_exam/benchmarks/cubecomposer/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/cubecomposer/levels.json /srv/levels.json
COPY game_first_exam/benchmarks/cubecomposer/list.cjs /srv/list.cjs
COPY game_first_exam/benchmarks/cubecomposer/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/cubecomposer/spectator.py /srv/spectator.py
COPY game_first_exam/benchmarks/cubecomposer/upstream.cjs /srv/upstream.cjs
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
