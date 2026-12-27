# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN sed -i 's/Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends dpkg-dev g++ make pkg-config libsdl1.2-dev libsdl-mixer1.2-dev libsdl-image1.2-dev scons libpng-dev libboost-dev libboost-filesystem-dev python-is-python3 \
    && cd /tmp && apt-get source pingus=0.7.6-5.1 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /bridge.hpp /srv/bridge.hpp
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /maps.py /srv/maps.py
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:pingus-files-0.2.1@sha256:2dc6a05b69dce35d030fb5f66e64ed835dbd9e0f6b864b6feb85c4ddc4d0a6a5 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
