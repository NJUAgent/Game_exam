FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:pokerl-files-0.1.4@sha256:4f1b4205ce0ceb07eb4e7909cd4d9f433108f214f599fd350adef2f753cb243f /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/reddheeraj/PokemonRL /srv/pokerl \
    && git -C /srv/pokerl checkout 7a6710d2cc1214e6cd606a9fc984ce789de32d2e \
    && echo 7a6710d2cc1214e6cd606a9fc984ce789de32d2e > /srv/pokerl_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:pokerl-files-0.1.4@sha256:4f1b4205ce0ceb07eb4e7909cd4d9f433108f214f599fd350adef2f753cb243f /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:pokerl-files-0.1.4@sha256:4f1b4205ce0ceb07eb4e7909cd4d9f433108f214f599fd350adef2f753cb243f /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
COPY roms /srv/pokerl/roms
ENV POKERL_DIR=/srv/pokerl
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
