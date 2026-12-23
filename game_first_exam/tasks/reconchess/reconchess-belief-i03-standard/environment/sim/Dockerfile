FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 STOCKFISH_EXECUTABLE=/usr/games/stockfish
RUN apt-get -o Acquire::Retries=2 update && apt-get install -y --no-install-recommends stockfish=15.1-4
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps --require-hashes -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /serve.py /srv/serve.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /opponents.py /srv/opponents.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
CMD ["python3", "/srv/serve.py"]
