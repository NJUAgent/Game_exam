FROM docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370
ENV PYTHONUNBUFFERED=1 LIBGL_ALWAYS_SOFTWARE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb xauth libglib2.0-0 libgl1 libglu1-mesa libgl1-mesa-dri libegl1 libgles2 \
    libsdl2-2.0-0 libfreetype6 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.2.0@sha256:324f04a78919072fde41caeceffd7adc9ee9a4105eb058897c355717b17dbbd4 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN echo f63c649c688adda1accad5f86731aad96606388a > /srv/evogym_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.2.0@sha256:324f04a78919072fde41caeceffd7adc9ee9a4105eb058897c355717b17dbbd4 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.2.0@sha256:324f04a78919072fde41caeceffd7adc9ee9a4105eb058897c355717b17dbbd4 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV EVOGYM_COMMIT_FILE=/srv/evogym_commit.txt
WORKDIR /srv
CMD ["xvfb-run", "-a", "python3", "/srv/server.py"]
