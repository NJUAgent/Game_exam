# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /engine.mjs /srv/engine.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /events.py /srv/events.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /native.mjs /srv/native.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.1.0@sha256:a0ad6b0b1be450e8e163273f5c0bc918d14d2896f9e2bc3f332dc79460de72dc /upstream.json /srv/upstream.json
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
