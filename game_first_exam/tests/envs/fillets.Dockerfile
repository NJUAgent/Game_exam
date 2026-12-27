# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN sed -i 's/Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends dpkg-dev g++ make pkg-config libsdl1.2-dev libsdl-mixer1.2-dev libsdl-image1.2-dev liblua5.1-0-dev libsdl-ttf2.0-dev libboost-dev fillets-ng-data=1.0.1-1.1 fonts-freefont-ttf \
    && cd /tmp && apt-get source fillets-ng=1.0.1-4 && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/fillets/bridge.hpp /srv/bridge.hpp
COPY game_first_exam/benchmarks/fillets/build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY game_first_exam/benchmarks/fillets/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY game_first_exam/benchmarks/fillets/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/fillets/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/fillets/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/fillets/native.py /srv/native.py
COPY game_first_exam/benchmarks/fillets/rooms.json /srv/rooms.json
COPY game_first_exam/benchmarks/fillets/spectator.py /srv/spectator.py
ENV PYTHONPATH=/srv
WORKDIR /repo
