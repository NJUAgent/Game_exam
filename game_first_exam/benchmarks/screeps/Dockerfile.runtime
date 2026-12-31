FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS python
COPY game_first_exam/tests/envs/locks/common.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt

FROM node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3 AS engine
ARG SOURCE_COMMIT=703645f408dbe770cbe8cb640c5ed8995f5e1c44
WORKDIR /engine
RUN curl -fsSL --retry 4 "https://codeload.github.com/screepers/screeps-server-mockup/tar.gz/${SOURCE_COMMIT}" -o /tmp/upstream.tgz \
    && tar -xzf /tmp/upstream.tgz --strip-components=1 \
    && rm /tmp/upstream.tgz \
    && git config --global url.https://github.com/.insteadOf ssh://git@github.com/ \
    && NODE_OPTIONS="--no-node-snapshot --openssl-legacy-provider" npm_config_nodedir=/usr/local npm_config_jobs=2 npm ci

FROM engine
COPY --from=python /usr/local /opt/python
ENV PATH=/opt/python/bin:$PATH LD_LIBRARY_PATH=/opt/python/lib \
    NODE_PATH=/engine/node_modules NODE_OPTIONS=--no-node-snapshot PYTHONDONTWRITEBYTECODE=1
WORKDIR /repo
