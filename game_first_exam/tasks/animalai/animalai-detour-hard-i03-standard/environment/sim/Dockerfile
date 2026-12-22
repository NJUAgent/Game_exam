FROM docker.io/library/python:3.14-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7
ENV PYTHONUNBUFFERED=1 LIBGL_ALWAYS_SOFTWARE=1 ANIMALAI_CACHE=/srv/animalai-cache
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb xauth ca-certificates git curl \
    libglib2.0-0 libgl1 libglu1-mesa libgl1-mesa-dri libegl1 libgles2 libgbm1 \
    libx11-6 libxrandr2 libxcursor1 libxinerama1 libxi6 libxext6 libxfixes3 libxrender1 \
    libasound2 libpulse0 libgstreamer1.0-0 libgstreamer-plugins-base1.0-0 libgomp1 \
    libsdl2-2.0-0 libfreetype6 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:animalai-files-0.1.0@sha256:5d135f9ce2f91bee65ec27a7e206b96ee1efc8c29a7ff565d4e8f0f437a9b39b /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN python -c "from animalai.download import download_binary; print(download_binary())"
RUN echo a6404f8211379eaf9ad19b44b17944354986079c > /srv/animalai_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:animalai-files-0.1.0@sha256:5d135f9ce2f91bee65ec27a7e206b96ee1efc8c29a7ff565d4e8f0f437a9b39b /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:animalai-files-0.1.0@sha256:5d135f9ce2f91bee65ec27a7e206b96ee1efc8c29a7ff565d4e8f0f437a9b39b /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV ANIMALAI_COMMIT_FILE=/srv/animalai_commit.txt
WORKDIR /srv
CMD ["xvfb-run", "-a", "python3", "/srv/server.py"]
