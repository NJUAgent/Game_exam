FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY game_first_exam/tests/envs/locks/timdos.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps -r /requirements.txt
RUN python -m playwright install --with-deps chromium
RUN pip check

WORKDIR /repo
