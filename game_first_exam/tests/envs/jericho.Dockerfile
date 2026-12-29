FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends build-essential ca-certificates && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/jericho/requirements.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps setuptools==84.2.1 \
    && pip install --no-cache-dir --no-build-isolation --no-deps -r /requirements.txt \
    && pip check
ADD --checksum=sha256:258199e5fb7b494d3c6e60cc4fbe466b08f729e90a06753db49f4af7bfdca2d5 https://www.ifarchive.org/if-archive/games/zcode/spirit.z5 /roms/spirit.z5
ADD --checksum=sha256:7378f6ce08153beb2f75b05054b70c4c4589a34c4f6f6295349115359dfb326f https://www.ifarchive.org/if-archive/games/zcode/temple.z5 /roms/temple.z5
ADD --checksum=sha256:f6b0b9b5f4ff8890ab481b11e63ea18350b43640c88a9b8c23d6a2b269f9a040 https://raw.githubusercontent.com/BYU-PCCL/z-machine-games/bfd7544aa1f50549fc327bd4eb3bc8144bfd80ea/jericho-game-suite/detective.z5 /roms/detective.z5
WORKDIR /repo
