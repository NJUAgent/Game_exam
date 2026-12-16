FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.1.0@sha256:0396b60f663739c3b28be3eaf8d4ad883afc3749509149a87ce50c7a1fd77387 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/manny405/sapai /srv/sapai \
    && git -C /srv/sapai checkout e4c2496ded1f4f79cba1de9d10f2e7aaea11829a \
    && echo e4c2496ded1f4f79cba1de9d10f2e7aaea11829a > /srv/sapai_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.1.0@sha256:0396b60f663739c3b28be3eaf8d4ad883afc3749509149a87ce50c7a1fd77387 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.1.0@sha256:0396b60f663739c3b28be3eaf8d4ad883afc3749509149a87ce50c7a1fd77387 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV SAPAI_DIR=/srv/sapai
ENV SAPAI_COMMIT_FILE=/srv/sapai_commit.txt
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
