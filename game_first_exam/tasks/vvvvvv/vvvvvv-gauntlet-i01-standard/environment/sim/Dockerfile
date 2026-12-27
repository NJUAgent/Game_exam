# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS pydeps
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt

# Keep native dependency and compilation layers reusable when only rooms or adapters change.
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends cmake g++ make libsdl2-dev libsdl2-mixer-dev && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:a3366aab9e8462d330044ab1ec63927e9f5c3801c0ed96b24f08c553dcb911e9 https://codeload.github.com/TerryCavanagh/VVVVVV/tar.gz/refs/tags/2.3.6 /tmp/vvv.tgz
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /input.inc /srv/input.inc
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /instrument.py /srv/instrument.py
RUN mkdir -p /opt/vvvvvv && tar xzf /tmp/vvv.tgz -C /opt/vvvvvv --strip-components=1 && python /srv/instrument.py /opt/vvvvvv && cmake -S /opt/vvvvvv/desktop_version -B /tmp/vbuild -DMAKEANDPLAY=ON -DENABLE_WARNINGS=OFF && cmake --build /tmp/vbuild -j2 && cp /tmp/vbuild/VVVVVV /opt/vvvvvv/VVVVVV && rm -rf /tmp/vbuild
COPY --from=pydeps /usr/local/ /usr/local/
COPY --from=pydeps /srv/requirements.txt /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /native_game.py /srv/native_game.py
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /pendulum.vvvvvv /srv/pendulum.vvvvvv
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /gauntlet.vvvvvv /srv/gauntlet.vvvvvv
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /relay.vvvvvv /srv/relay.vvvvvv
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /undertow.vvvvvv /srv/undertow.vvvvvv
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /needle.vvvvvv /srv/needle.vvvvvv
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:vvvvvv-files-0.6.1@sha256:b6337fb7008143d78d0fe8fb80e9025df370f15056bd0607bafc37e3c00e9f40 /switchback.vvvvvv /srv/switchback.vvvvvv
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=localhost/game-exam-assets/vvvvvv:v1@sha256:003f337571ecbaf87a37734922f3a8b635a2fee2465dc8821b897adb7aebbdae / /opt/game/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
