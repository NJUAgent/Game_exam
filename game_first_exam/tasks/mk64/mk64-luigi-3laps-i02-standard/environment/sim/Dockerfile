FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential \
    xvfb libsdl2-2.0-0 libgl1 libglib2.0-0 \
    mupen64plus-ui-console mupen64plus-audio-all mupen64plus-input-all mupen64plus-rsp-all mupen64plus-video-all libmupen64plus2 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:mk64-files-0.1.0@sha256:7ec4ca05168d6389be0cf7655711e6e59e6cf8b40f77f948ae1788c8fc819f12 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN git clone https://github.com/bzier/gym-mupen64plus /srv/gym-mupen64plus \
    && git -C /srv/gym-mupen64plus checkout 61228ff1d028f0eaf7215bd4446aee6ff7883951 \
    && echo 61228ff1d028f0eaf7215bd4446aee6ff7883951 > /srv/gym_mupen64plus_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:mk64-files-0.1.0@sha256:7ec4ca05168d6389be0cf7655711e6e59e6cf8b40f77f948ae1788c8fc819f12 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:mk64-files-0.1.0@sha256:7ec4ca05168d6389be0cf7655711e6e59e6cf8b40f77f948ae1788c8fc819f12 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV MK64_DIR=/srv/gym-mupen64plus
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
