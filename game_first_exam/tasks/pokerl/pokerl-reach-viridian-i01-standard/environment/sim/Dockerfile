FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:pokerl-files-0.2.0@sha256:f8d23531a5785249dcbe893fcd9901eb9f02c82f6f85d10e9d9985d33a2bf78f /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/reddheeraj/PokemonRL /srv/pokerl \
    && git -C /srv/pokerl checkout 7a6710d2cc1214e6cd606a9fc984ce789de32d2e \
    && echo 7a6710d2cc1214e6cd606a9fc984ce789de32d2e > /srv/pokerl_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:pokerl-files-0.2.0@sha256:f8d23531a5785249dcbe893fcd9901eb9f02c82f6f85d10e9d9985d33a2bf78f /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:pokerl-files-0.2.0@sha256:f8d23531a5785249dcbe893fcd9901eb9f02c82f6f85d10e9d9985d33a2bf78f /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
COPY roms /srv/pokerl/roms
COPY --from=localhost/game-exam:pokerl-rom-1@sha256:cbfa664d4780518bf7f61ba038e436d3f651869a0eab1a01b497837923321d78 /PokemonRed.gb /srv/pokerl/roms/sequence4_pallet_town/PokemonRed.gb
ENV POKERL_DIR=/srv/pokerl
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
