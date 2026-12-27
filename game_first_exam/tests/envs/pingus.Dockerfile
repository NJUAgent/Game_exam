# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN sed -i 's/Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends dpkg-dev g++ make pkg-config libsdl1.2-dev libsdl-mixer1.2-dev libsdl-image1.2-dev scons libpng-dev libboost-dev libboost-filesystem-dev python-is-python3 \
    && cd /tmp && apt-get source pingus=0.7.6-5.1 && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/pingus/bridge.hpp /srv/bridge.hpp
COPY game_first_exam/benchmarks/pingus/build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY game_first_exam/benchmarks/pingus/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY game_first_exam/benchmarks/pingus/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/pingus/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/pingus/maps.py /srv/maps.py
COPY game_first_exam/benchmarks/pingus/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/pingus/spectator.py /srv/spectator.py
ENV PYTHONPATH=/srv
WORKDIR /repo
