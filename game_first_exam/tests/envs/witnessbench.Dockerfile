FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs npm git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY game_first_exam/tests/envs/locks/witnessbench.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps -r /requirements.txt

# arcengine games and the harness packages from the pinned commit.
ARG WITNESSBENCH_COMMIT=678d557a96cb0903151e9f0a783e53c438b77a81
RUN git clone --filter=blob:none https://github.com/fleet-ai/witnessbench.git /opt/witnessbench \
    && cd /opt/witnessbench && git checkout $WITNESSBENCH_COMMIT \
    && pip install --no-cache-dir --no-deps .
RUN pip check

WORKDIR /repo
