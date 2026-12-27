# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN sed -i 's/Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends dpkg-dev g++ make pkg-config libsdl1.2-dev libsdl-mixer1.2-dev libsdl-image1.2-dev liblua5.1-0-dev libsdl-ttf2.0-dev libboost-dev fillets-ng-data=1.0.1-1.1 fonts-freefont-ttf \
    && cd /tmp && apt-get source fillets-ng=1.0.1-4 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /bridge.hpp /srv/bridge.hpp
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /native.py /srv/native.py
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /rooms.json /srv/rooms.json
COPY --from=ghcr.io/mll-lab-nu/efe:fillets-files-0.2.2@sha256:6d038cc7c5f434f8af139f1250c1d4c491c3a72a4f12fa7d978eeb61e1386c5c /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
