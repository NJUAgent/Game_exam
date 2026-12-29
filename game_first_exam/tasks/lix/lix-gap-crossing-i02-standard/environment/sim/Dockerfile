FROM docker.io/library/python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl gcc libc6-dev ldc dub \
    liballegro5-dev liballegro-acodec5-dev liballegro-audio5-dev liballegro-image5-dev liballegro-ttf5-dev \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:49146738fb552277863762e4f7edd84b16e8d8b9e3c2542586f93aa8b7e68013 https://codeload.github.com/SimonN/LixD/tar.gz/refs/tags/v0.10.36 /tmp/lix.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:lix-files-3.0.0@sha256:cfc811a949152a521885ed1cafc519fedf82b98ec906bbd8411afe48bce1caf1 /install-native.sh /bridge.d /dub-archives.txt /tmp/
RUN sh /tmp/install-native.sh /tmp/lix.tar.gz /opt/lix

FROM docker.io/library/python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONUNBUFFERED=1 LIX_HOME=/opt/lix
RUN apt-get update && apt-get install -y --no-install-recommends libphobos2-ldc-shared110 \
    liballegro5.2t64 liballegro-acodec5.2t64 liballegro-audio5.2t64 liballegro-image5.2t64 liballegro-ttf5.2t64 libenet7 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/lix /opt/lix
COPY --from=ghcr.io/mll-lab-nu/efe:lix-files-3.0.0@sha256:cfc811a949152a521885ed1cafc519fedf82b98ec906bbd8411afe48bce1caf1 /adapter.py /instance_schema.py /metric_rules.py /requirements.txt /srv/
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY instance.json level.txt /srv/
RUN mkdir -p /data
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
