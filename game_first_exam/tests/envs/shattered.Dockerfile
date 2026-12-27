# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jdk-headless curl && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/shattered/build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY game_first_exam/benchmarks/shattered/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY game_first_exam/benchmarks/shattered/Expedition.java /srv/Expedition.java
RUN javac -encoding UTF-8 --release 11 -classpath '/libgdx/*:/opt/spd' -d /opt/spd /srv/Expedition.java
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY game_first_exam/benchmarks/shattered/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/shattered/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/shattered/maps.py /srv/maps.py
COPY game_first_exam/benchmarks/shattered/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/shattered/spectator.py /srv/spectator.py
ENV PYTHONPATH=/srv
WORKDIR /repo
