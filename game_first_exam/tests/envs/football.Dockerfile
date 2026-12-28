FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get -o Acquire::Retries=3 update && apt-get -o Acquire::Retries=3 install -y --no-install-recommends cmake build-essential python3-dev python3-venv libgl1-mesa-dev libsdl2-dev libsdl2-image-dev libsdl2-ttf-dev libsdl2-gfx-dev libboost-python-dev libboost-thread-dev libboost-system-dev libboost-filesystem-dev libdirectfb-dev xvfb xauth && rm -rf /var/lib/apt/lists/*
RUN /usr/bin/python3 -m venv /opt/football
ENV PATH=/opt/football/bin:$PATH SDL_AUDIODRIVER=dummy
RUN pip install --no-cache-dir setuptools==75.8.2 wheel==0.45.1 numpy==1.26.4 pygame==2.6.1 opencv-python-headless==4.11.0.86 psutil==7.0.0 gym==0.23.1 absl-py==2.2.2 six==1.17.0 imageio==2.37.0 imageio-ffmpeg==0.6.0
ADD --checksum=sha256:458100b893aaa530fa269a8ac17484e6f05812e266c81712834dfefc7ecd196b https://codeload.github.com/google-research/football/tar.gz/3d9e754720a95621bba6475c4d3b0d56fe919014 /tmp/gfootball.tar.gz
RUN mkdir -p /tmp/gfootball && tar -xzf /tmp/gfootball.tar.gz --strip-components=1 -C /tmp/gfootball \
    && sed -i -e '/^PARALLELISM=/c PARALLELISM=2' -e 's@cmake \. @cmake . -DPython_INCLUDE_DIR=/usr/include/python3.11 -DPython_LIBRARY=/usr/lib/x86_64-linux-gnu/libpython3.11.so @' /tmp/gfootball/gfootball/build_game_engine.sh \
    && pip install --no-cache-dir --no-build-isolation --no-deps /tmp/gfootball \
    && rm -rf /tmp/gfootball /tmp/gfootball.tar.gz
ENV PYTHONUNBUFFERED=1 SDL_AUDIODRIVER=dummy
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:football-files-1.0.0@sha256:6793dde401bf09f6796ae6262de644f4f138517bf3a2171156a6bb249a5715fc /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:football-files-1.0.0@sha256:6793dde401bf09f6796ae6262de644f4f138517bf3a2171156a6bb249a5715fc /instance_schema.py /srv/instance_schema.py
COPY game_first_exam/tasks/football/football-pass-and-finish-i01-standard/environment/sim/instance.json /srv/instance.json
WORKDIR /repo
CMD ["python3", "/srv/server.py"]
