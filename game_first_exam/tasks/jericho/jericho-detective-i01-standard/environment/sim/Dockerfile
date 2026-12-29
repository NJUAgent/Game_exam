FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:jericho-files-0.5.0@sha256:a5c2ae22b8bf0dd22dbc825cd0b69e446ad31d87323e6df5e72b09f289ef4aa5 /requirements.txt /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends build-essential ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --no-deps setuptools==84.2.1 \
    && pip install --no-cache-dir --no-build-isolation --no-deps -r /srv/requirements.txt \
    && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:jericho-files-0.5.0@sha256:a5c2ae22b8bf0dd22dbc825cd0b69e446ad31d87323e6df5e72b09f289ef4aa5 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:jericho-files-0.5.0@sha256:a5c2ae22b8bf0dd22dbc825cd0b69e446ad31d87323e6df5e72b09f289ef4aa5 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:jericho-files-0.5.0@sha256:a5c2ae22b8bf0dd22dbc825cd0b69e446ad31d87323e6df5e72b09f289ef4aa5 /live_server.py /srv/live_server.py
COPY instance.json /srv/instance.json
ADD --checksum=sha256:f6b0b9b5f4ff8890ab481b11e63ea18350b43640c88a9b8c23d6a2b269f9a040 https://raw.githubusercontent.com/BYU-PCCL/z-machine-games/bfd7544aa1f50549fc327bd4eb3bc8144bfd80ea/jericho-game-suite/detective.z5 /srv/detective.z5
WORKDIR /srv
CMD ["python3", "/srv/live_server.py"]
