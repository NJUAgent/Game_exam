# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/neverball/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/neverball/GPL-2.0.txt /srv/GPL-2.0.txt
COPY game_first_exam/benchmarks/neverball/GPL-3.0.txt /srv/GPL-3.0.txt
COPY game_first_exam/benchmarks/neverball/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/neverball/build.py /srv/build.py
COPY game_first_exam/benchmarks/neverball/dimensions.json /srv/dimensions.json
COPY game_first_exam/benchmarks/neverball/driver.c /srv/driver.c
COPY game_first_exam/benchmarks/neverball/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/neverball/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/neverball/source.tar.gz /srv/source.tar.gz
COPY game_first_exam/benchmarks/neverball/spectator.py /srv/spectator.py
RUN python /srv/build.py /opt/neverball
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
