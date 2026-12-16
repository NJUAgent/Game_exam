# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN sed -i 's/Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends dpkg-dev g++ make pkg-config libsdl1.2-dev libsdl-mixer1.2-dev libsdl-image1.2-dev liblua5.1-0-dev libsdl-ttf2.0-dev libboost-dev fillets-ng-data=1.0.1-1.1 fonts-freefont-ttf \
    && cd /tmp && apt-get source fillets-ng=1.0.1-4 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /bridge.hpp /srv/bridge.hpp
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /native.py /srv/native.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /rooms.json /srv/rooms.json
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.1.0@sha256:5ad9f48c59876ef0c5f04c6e700306f4cc222d864ca91a0390ed28561db15da3 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
