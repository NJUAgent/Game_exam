FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home qwop

RUN --mount=type=bind,from=qwop_upstream,target=/upstream \
    cd /upstream \
    && printf '%s\n' \
        'd91673537bfb87b422b25b3391a7d0fea68fe79cde9dac446ee031501322f3fd  qwop_gym-1.0.1-py3-none-any.whl' \
        'da9b65116d3a2ce36e8a6617ae2c9d16da8519b9ed38ae3d4ff31d7cef5b1e21  QWOP.min.js' \
        | sha256sum -c - \
    && python -m venv /opt/qwop \
    && /opt/qwop/bin/pip install --no-cache-dir ./qwop_gym-1.0.1-py3-none-any.whl \
        gymnasium==0.29.1 numpy==1.26.4 selenium==4.15.2 websockets==11.0.3 \
        pygame==2.6.1 Pillow==10.4.0 PyYAML==6.0.2 \
        imageio==2.37.0 imageio-ffmpeg==0.6.0 \
    && /opt/qwop/bin/pip check \
    && /opt/qwop/bin/qwop-gym patch < QWOP.min.js

RUN mkdir -p /opt/game-exam \
    && printf '%s\n' '#!/bin/sh' 'exec /usr/bin/chromium --headless=new --no-sandbox "$@"' \
        > /opt/game-exam/chromium-headless \
    && chmod 0755 /opt/game-exam/chromium-headless
ENV PYTHONDONTWRITEBYTECODE=1 PATH="/opt/qwop/bin:$PATH"
USER qwop
