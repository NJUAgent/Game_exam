# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/vvvvvv/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY game_first_exam/benchmarks/vvvvvv/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/vvvvvv/input.inc /srv/input.inc
COPY game_first_exam/benchmarks/vvvvvv/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/vvvvvv/instrument.py /srv/instrument.py
COPY game_first_exam/benchmarks/vvvvvv/native_game.py /srv/native_game.py
COPY game_first_exam/benchmarks/vvvvvv/pendulum.vvvvvv /srv/pendulum.vvvvvv
COPY game_first_exam/benchmarks/vvvvvv/gauntlet.vvvvvv /srv/gauntlet.vvvvvv
COPY game_first_exam/benchmarks/vvvvvv/relay.vvvvvv /srv/relay.vvvvvv
COPY game_first_exam/benchmarks/vvvvvv/undertow.vvvvvv /srv/undertow.vvvvvv
COPY game_first_exam/benchmarks/vvvvvv/needle.vvvvvv /srv/needle.vvvvvv
COPY game_first_exam/benchmarks/vvvvvv/spectator.py /srv/spectator.py
COPY game_first_exam/benchmarks/vvvvvv/switchback.vvvvvv /srv/switchback.vvvvvv
RUN apt-get update && apt-get install -y --no-install-recommends cmake g++ make libsdl2-dev libsdl2-mixer-dev && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:a3366aab9e8462d330044ab1ec63927e9f5c3801c0ed96b24f08c553dcb911e9 https://codeload.github.com/TerryCavanagh/VVVVVV/tar.gz/refs/tags/2.3.6 /tmp/vvv.tgz
RUN mkdir -p /opt/vvvvvv && tar xzf /tmp/vvv.tgz -C /opt/vvvvvv --strip-components=1 && python /srv/instrument.py /opt/vvvvvv && cmake -S /opt/vvvvvv/desktop_version -B /tmp/vbuild -DMAKEANDPLAY=ON -DENABLE_WARNINGS=OFF && cmake --build /tmp/vbuild -j2 && cp /tmp/vbuild/VVVVVV /opt/vvvvvv/VVVVVV && rm -rf /tmp/vbuild
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
