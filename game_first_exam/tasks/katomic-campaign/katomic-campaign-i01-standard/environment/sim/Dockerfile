FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS builder
RUN apt-get update && apt-get install -y --no-install-recommends cmake g++ make qtbase5-dev \
    libkf5config-dev libkf5i18n-dev libkf5kdegames-dev \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:40e8c7b842f6b89d3f7f66b9d2f9be1156ce6c150411b6435e1c1f874ed93945 https://codeload.github.com/KDE/katomic/tar.gz/1975ee4b967b16b5565198d39b36003fa22cc5a7 /tmp/katomic.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /CMakeLists.txt /bridge.cpp /build-native.sh /tmp/bridge/
RUN sh /tmp/bridge/build-native.sh /tmp/katomic.tar.gz

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 QT_QPA_PLATFORM=offscreen XDG_DATA_DIRS=/opt/katomic/share
RUN apt-get update && apt-get install -y --no-install-recommends libkf5kdegames7 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/katomic /opt/katomic
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /requirements.txt /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /single_board.py /srv/single_board.py
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /assembly_rules.py /srv/assembly_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /adapter.py /instance_schema.py /metric_rules.py /srv/
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
