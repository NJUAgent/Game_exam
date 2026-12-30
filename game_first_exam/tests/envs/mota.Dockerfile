# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/mota/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY game_first_exam/benchmarks/mota/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/mota/boot.js /srv/boot.js
COPY game_first_exam/benchmarks/mota/browser.js /srv/browser.js
COPY game_first_exam/benchmarks/mota/engine.cjs /srv/engine.cjs
COPY game_first_exam/benchmarks/mota/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/mota/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/mota/native_game.py /srv/native_game.py
COPY game_first_exam/benchmarks/mota/sources.json /srv/sources.json
COPY game_first_exam/benchmarks/mota/spectator.py /srv/spectator.py
COPY --from=localhost/game-exam-assets/mota:5184@sha256:646d4fdbb706aa4a7813d4f3e02fd57b12080a081972835da66f1fc33f203af4 / /opt/mota/
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
