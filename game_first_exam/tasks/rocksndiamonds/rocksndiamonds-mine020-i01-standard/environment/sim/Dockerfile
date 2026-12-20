# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:rocksndiamonds-files-0.3.1@sha256:0405195661eea2371a647b17edf0a1fd8bfff5ba5669e91815750a130c706ce4 /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates build-essential git cmake perl zlib1g-dev && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:rocksndiamonds-files-0.3.1@sha256:0405195661eea2371a647b17edf0a1fd8bfff5ba5669e91815750a130c706ce4 /controller.cpp /srv/controller.cpp
COPY --from=ghcr.io/mll-lab-nu/efe:rocksndiamonds-files-0.3.1@sha256:0405195661eea2371a647b17edf0a1fd8bfff5ba5669e91815750a130c706ce4 /build.sh /srv/build.sh
ADD --checksum=sha256:de81cff13ca2ed1b0fcd4549eb9588bb8c1cb6a1ba32320e6a6b07e4c1d528c3 https://codeload.github.com/tuero/rocksndiamonds/tar.gz/f94c422741e2690160238e2b0c2ae6e716b7cfce /tmp/rnd.tar.gz
ADD --checksum=sha256:25ff16fcd5e7c9b6658f387f6fffed52a457b470cf04aad39234b0a8f2bbdd13 https://codeload.github.com/catchorg/Catch2/tar.gz/9a8963133fb7ce9ce31802160d8e351e0ac5527c /tmp/catch.tar.gz
ADD --checksum=sha256:69afa38b0b5559fc965d6476c61500d78c0acfdacc8c82715ca907a7e99f4aa3 https://codeload.github.com/SergiusTheBest/plog/tar.gz/293164468998b2ff8d4d13684c065f736ec68fb4 /tmp/plog.tar.gz
# The engine declares setup in system.h and defines it in system.c.
RUN mkdir -p /opt/rnd && cd /opt/rnd && \
    tar -xzf /tmp/rnd.tar.gz --strip-components=1 -C . && \
    tar -xzf /tmp/catch.tar.gz --strip-components=1 -C src/ai/extern/Catch2 && \
    tar -xzf /tmp/plog.tar.gz --strip-components=1 -C src/ai/extern/plog && \
    sed -i 's/^struct SetupInfo[[:space:]]\+setup;$/extern struct SetupInfo setup;/' src/main.c && \
    sh /srv/build.sh /srv/controller.cpp
RUN pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:rocksndiamonds-files-0.3.1@sha256:0405195661eea2371a647b17edf0a1fd8bfff5ba5669e91815750a130c706ce4 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:rocksndiamonds-files-0.3.1@sha256:0405195661eea2371a647b17edf0a1fd8bfff5ba5669e91815750a130c706ce4 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:rocksndiamonds-files-0.3.1@sha256:0405195661eea2371a647b17edf0a1fd8bfff5ba5669e91815750a130c706ce4 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
