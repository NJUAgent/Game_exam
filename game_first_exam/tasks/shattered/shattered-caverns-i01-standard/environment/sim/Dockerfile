# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jdk-headless curl && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /build.sh /srv/build.sh
RUN sh /srv/build.sh
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /Expedition.java /srv/Expedition.java
RUN javac -encoding UTF-8 --release 11 -classpath '/libgdx/*:/opt/spd' -d /opt/spd /srv/Expedition.java
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /maps.py /srv/maps.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:shattered-files-0.2.1@sha256:9e5a455b2ee07d04f09dd76ddb533b472bc0b57766283219f3d23452d931d47d /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
