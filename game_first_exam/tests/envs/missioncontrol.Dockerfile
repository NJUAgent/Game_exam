# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/missioncontrol/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/missioncontrol/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/missioncontrol/dependencies.py /srv/dependencies.py
COPY game_first_exam/benchmarks/missioncontrol/engine.cjs /srv/engine.cjs
COPY game_first_exam/benchmarks/missioncontrol/events.py /srv/events.py
COPY game_first_exam/benchmarks/missioncontrol/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/missioncontrol/loader.cjs /srv/loader.cjs
COPY game_first_exam/benchmarks/missioncontrol/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/missioncontrol/spectator.py /srv/spectator.py
COPY game_first_exam/benchmarks/missioncontrol/upstream.json /srv/upstream.json
RUN cd /srv && python dependencies.py
ENV NODE_PATH=/srv/node_modules
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
