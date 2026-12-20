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
ADD --checksum=sha256:a048898222d785a2a5a1ee6adec3b0a64ea234d983ac809b0af10fbc16a3f9a4 https://h5mota.com/games/51/main.js /opt/mota/main.js
ADD --checksum=sha256:da9b88d66d1c55cd7d9194af09a3db016942c4fb26dfbfa5d14f2c934bba17f1 https://h5mota.com/games/51/libs/libs.min.js?v=5184 /opt/mota/libs.min.js
ADD --checksum=sha256:23469f22560e8afb2d94bd288983c179d3f44d3b95846f6e42749a3e427a70c7 https://h5mota.com/games/51/project/project.min.js?v=5184 /opt/mota/project.min.js
ADD --checksum=sha256:85f10c5aaadc873afecb2ab0fb25b5eb09f4ac4332768c64cd31f969e68e6def https://h5mota.com/games/51/project/floors.min.js?v=5184 /opt/mota/floors.min.js
ADD --checksum=sha256:4c09d32507760252ea4fd3364d4ec61639e88fd4887f02de667a44b4b90feb6e https://h5mota.com/games/51/libs/thirdparty/lz-string.min.js /opt/mota/lz-string.min.js
ADD --checksum=sha256:55b657b7820ee355bcb0ede31151f89dcb95745a00c507552ff498819543893e https://h5mota.com/games/51/libs/thirdparty/priority-queue.min.js /opt/mota/priority-queue.min.js
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
