# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/mirrorisles/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY game_first_exam/benchmarks/mirrorisles/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/mirrorisles/causeway.txt /srv/causeway.txt
COPY game_first_exam/benchmarks/mirrorisles/lagoon.txt /srv/lagoon.txt
COPY game_first_exam/benchmarks/mirrorisles/engine.cjs /srv/engine.cjs
COPY game_first_exam/benchmarks/mirrorisles/foundry.txt /srv/foundry.txt
COPY game_first_exam/benchmarks/mirrorisles/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/mirrorisles/native_game.py /srv/native_game.py
COPY game_first_exam/benchmarks/mirrorisles/spectator.py /srv/spectator.py
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:d723e10fa51bd55096fa7857c26f1a22e59c5241646135d8e2b93aed59c707cd https://alan.draknek.org/games/puzzlescript/js/puzzlescript-2025-12-16.js /opt/mirror/mirror-engine.js
ADD --checksum=sha256:2b80842361900b41b86591e0899fc4251b8e05ed73631485c512a47248b916d4 https://gist.githubusercontent.com/Draknek/219a7db6511dad557b84/raw/f93419785957763e4bacab710ce9551b01a7b99a/script.txt /opt/mirror/mirrors.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
