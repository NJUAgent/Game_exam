FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1

ARG APT_MIRROR="mirrors.tuna.tsinghua.edu.cn"
RUN if [ -n "$APT_MIRROR" ]; then sed -i "s|deb.debian.org|$APT_MIRROR|g" /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list 2>/dev/null || true; fi \
    && apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/mll-lab-nu/efe:witnessbench-files-0.4.1@sha256:43b1ac00b944892d207159686b8e90a81d0afbbc4b2b037f0b9c8bd6908a9c36 /requirements.txt /srv/requirements.txt
ARG PIP_INDEX_URL="https://pypi.tuna.tsinghua.edu.cn/simple"
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}}

ARG WITNESSBENCH_COMMIT=678d557a96cb0903151e9f0a783e53c438b77a81
RUN git clone --filter=blob:none https://github.com/fleet-ai/witnessbench.git /opt/witnessbench \
    && cd /opt/witnessbench && git checkout $WITNESSBENCH_COMMIT \
    && pip install --no-cache-dir --no-deps ${PIP_INDEX_URL:+-i ${PIP_INDEX_URL}} .

COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:witnessbench-files-0.4.1@sha256:43b1ac00b944892d207159686b8e90a81d0afbbc4b2b037f0b9c8bd6908a9c36 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:witnessbench-files-0.4.1@sha256:43b1ac00b944892d207159686b8e90a81d0afbbc4b2b037f0b9c8bd6908a9c36 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:witnessbench-files-0.4.1@sha256:43b1ac00b944892d207159686b8e90a81d0afbbc4b2b037f0b9c8bd6908a9c36 /boards.json /srv/boards.json
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
