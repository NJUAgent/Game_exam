FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/balatro/requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates build-essential git cmake perl zlib1g-dev && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/RealMyth21/balatro-bot.git /opt/bot && cd /opt/bot && git checkout 98ade1a1ceb92934cea5b9c8e7de6df0ed885e0c && python scripts/setup.py balatrobot && test "$(git -C vendor/balatrobot rev-parse HEAD)" = 9052d76f14723293f6c6b2cecaa791a5c4ae68f3 && python scripts/setup.py luajit
ENV PYTHONPATH=/opt/bot BALATRO_SRC=/opt/game ENGINE_UNLOCK_ALL=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
ENV PYTHONPATH=/srv:/opt/bot
WORKDIR /repo
