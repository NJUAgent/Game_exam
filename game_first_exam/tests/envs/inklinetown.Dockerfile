# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/inklinetown/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=docker.io/library/node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 /usr/local/bin/node /usr/local/bin/node
COPY game_first_exam/benchmarks/inklinetown/runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/inklinetown
COPY game_first_exam/benchmarks/inklinetown/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/inklinetown/commands.py /srv/commands.py
COPY game_first_exam/benchmarks/inklinetown/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/inklinetown/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/inklinetown/spectator.py /srv/spectator.py
COPY game_first_exam/benchmarks/inklinetown/town.mjs /srv/town.mjs
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
