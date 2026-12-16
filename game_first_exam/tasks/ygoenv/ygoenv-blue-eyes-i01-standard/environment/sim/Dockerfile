FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential curl \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.1.0@sha256:56a74925fdf5b9341c28d39dbc52668a9faea282017178eb106e1f7dd5baace3 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/sbl1996/ygo-agent /srv/ygo-agent \
    && git -C /srv/ygo-agent checkout dbf5142d49aab2e6beb4150788d4fffec39ae3e5 \
    && echo dbf5142d49aab2e6beb4150788d4fffec39ae3e5 > /srv/ygo_commit.txt
RUN curl -fsSL -o /srv/ygo-agent/ygoenv/ygoenv/ygopro/ygopro_ygoenv.so \
      https://github.com/sbl1996/ygo-agent/releases/download/v0.1/ygopro_ygoenv_cp312.so
RUN cd /srv/ygo-agent && make assets
RUN pip install --no-cache-dir -e /srv/ygo-agent/ygoenv
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.1.0@sha256:56a74925fdf5b9341c28d39dbc52668a9faea282017178eb106e1f7dd5baace3 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.1.0@sha256:56a74925fdf5b9341c28d39dbc52668a9faea282017178eb106e1f7dd5baace3 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV YGO_DIR=/srv/ygo-agent
ENV YGO_COMMIT_FILE=/srv/ygo_commit.txt
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
