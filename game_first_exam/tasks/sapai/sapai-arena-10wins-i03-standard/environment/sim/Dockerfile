FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.1.0@sha256:5c30ab90e37bf25805a5511be7019a6d8dc86f4dbc3684fe0246f45b39c8b298 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/manny405/sapai /srv/sapai \
    && git -C /srv/sapai checkout 3850d25b1646aa9f8696306c6b8df2a2f7b6aecd \
    && echo 3850d25b1646aa9f8696306c6b8df2a2f7b6aecd > /srv/sapai_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.1.0@sha256:5c30ab90e37bf25805a5511be7019a6d8dc86f4dbc3684fe0246f45b39c8b298 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.1.0@sha256:5c30ab90e37bf25805a5511be7019a6d8dc86f4dbc3684fe0246f45b39c8b298 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV SAPAI_DIR=/srv/sapai
ENV SAPAI_COMMIT_FILE=/srv/sapai_commit.txt
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
