FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS builder
RUN apt-get update && apt-get install -y --no-install-recommends cmake g++ make patch zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:ac60751f2d523ff32da50a66e8d4c07318a2c22f44f9ba9e3b0e8a1821ba19d2 https://codeload.github.com/burr-tools/burr-tools/tar.gz/99d0b0ebb3737a7bbcd264e9646bf777390d8cf6 /tmp/burr-tools.tar.gz
ADD --checksum=sha256:35cb5e0d78882f461ec39b17d8f09c2aceca761356f3ce948e3f3908289b8f2e https://codeload.github.com/elalish/manifold/tar.gz/refs/tags/v3.5.2 /tmp/manifold.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:burr-tools-files-0.4.0@sha256:71e7a3c2f1c5f2d285464bedb731c40078bdf2bbc7415df3f5a9626357972f74 /CMakeLists.txt /bridge.cpp /build-native.sh /path-witness.patch /tmp/bridge/
RUN sh /tmp/bridge/build-native.sh /tmp/burr-tools.tar.gz /tmp/manifold.tar.gz

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends librsvg2-bin \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/burr-tools /opt/burr-tools
COPY --from=ghcr.io/mll-lab-nu/efe:burr-tools-files-0.4.0@sha256:71e7a3c2f1c5f2d285464bedb731c40078bdf2bbc7415df3f5a9626357972f74 /adapter.py /instance_schema.py /metric_rules.py /requirements.txt /turning_server.py /srv/
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/turning_server.py"]
