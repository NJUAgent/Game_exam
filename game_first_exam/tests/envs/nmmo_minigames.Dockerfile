FROM docker.io/library/python:3.10.19-slim-bookworm@sha256:23f63358922e79a794f71be8f3723c84e5ccca9638af3f74456dc73d6184499e
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev bash \
    && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/nmmo_minigames/requirements.txt /native/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /native/requirements.txt
COPY game_first_exam/benchmarks/nmmo_minigames/SOURCE.json game_first_exam/benchmarks/nmmo_minigames/install_native.py /native/
COPY game_first_exam/benchmarks/nmmo_minigames/nmmo-2.1.2.tar.gz /native/nmmo-2.1.2.tar.gz
RUN python /native/install_native.py
WORKDIR /repo
