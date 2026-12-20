# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /runtime_files.py /srv/runtime_files.py
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /compile.cjs /srv/compile.cjs
RUN python /srv/runtime_files.py /opt/lllooot
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:lllooot-files-0.2.1@sha256:74e6c876410998ed4b341f89965f70f7ecb8487e5fcd965a07f2ef0753602041 /spectator.py /srv/spectator.py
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
