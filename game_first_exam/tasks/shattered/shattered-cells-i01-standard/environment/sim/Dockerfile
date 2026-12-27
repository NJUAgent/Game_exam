# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jdk-headless curl && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /Expedition.java /srv/Expedition.java
RUN javac -encoding UTF-8 --release 11 -classpath '/libgdx/*:/opt/spd' -d /opt/spd /srv/Expedition.java
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /maps.py /srv/maps.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.2@sha256:e6ee24eb49a89149523c73c8ed9843bcc4d446b9b17e63f1cf965029c7ef0fff /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
