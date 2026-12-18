FROM docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370
ENV PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
RUN apt-get update && apt-get install -y --no-install-recommends \
    git gcc g++ libglib2.0-0 libsdl2-2.0-0 libsdl2-image-2.0-0 \
    libsdl2-ttf-2.0-0 libsdl2-mixer-2.0-0 libfreetype6 libgl1 libglu1-mesa libegl1 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:create-files-0.1.0@sha256:9463d7e21d152255af47345ea87ad6c785a7fd4db8a38040d6f2432c3e548784 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/clvrai/create /srv/create \
    && git -C /srv/create checkout 8d180cbdca01f4561655b889e82325a387afbeb6 \
    && echo 8d180cbdca01f4561655b889e82325a387afbeb6 > /srv/create_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:create-files-0.1.0@sha256:9463d7e21d152255af47345ea87ad6c785a7fd4db8a38040d6f2432c3e548784 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:create-files-0.1.0@sha256:9463d7e21d152255af47345ea87ad6c785a7fd4db8a38040d6f2432c3e548784 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV CREATE_DIR=/srv/create
ENV CREATE_COMMIT_FILE=/srv/create_commit.txt
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
