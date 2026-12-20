# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /actions.json /srv/actions.json
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /levels.json /srv/levels.json
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /list.cjs /srv/list.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:cubecomposer-files-0.2.1@sha256:f25da53614038bac46ec7cb0e4c39501ac698df26002ec338ca0bf9e85a232e7 /upstream.cjs /srv/upstream.cjs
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
