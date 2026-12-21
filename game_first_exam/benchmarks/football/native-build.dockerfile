RUN apt-get -o Acquire::Retries=3 update && apt-get -o Acquire::Retries=3 install -y --no-install-recommends cmake build-essential python3-dev python3-venv libgl1-mesa-dev libsdl2-dev libsdl2-image-dev libsdl2-ttf-dev libsdl2-gfx-dev libboost-python-dev libboost-thread-dev libboost-system-dev libboost-filesystem-dev libdirectfb-dev xvfb xauth && rm -rf /var/lib/apt/lists/*
RUN /usr/bin/python3 -m venv /opt/football
ENV PATH=/opt/football/bin:$PATH SDL_AUDIODRIVER=dummy
RUN pip install --no-cache-dir setuptools==75.8.2 wheel==0.45.1 numpy==1.26.4 pygame==2.6.1 opencv-python-headless==4.11.0.86 psutil==7.0.0 gym==0.23.1 absl-py==2.2.2 six==1.17.0 imageio==2.37.0 imageio-ffmpeg==0.6.0
ADD --checksum=sha256:458100b893aaa530fa269a8ac17484e6f05812e266c81712834dfefc7ecd196b https://codeload.github.com/google-research/football/tar.gz/3d9e754720a95621bba6475c4d3b0d56fe919014 /tmp/gfootball.tar.gz
RUN mkdir -p /tmp/gfootball && tar -xzf /tmp/gfootball.tar.gz --strip-components=1 -C /tmp/gfootball \
    && sed -i -e '/^PARALLELISM=/c PARALLELISM=2' -e 's@cmake \. @cmake . -DPython_INCLUDE_DIR=/usr/include/python3.11 -DPython_LIBRARY=/usr/lib/x86_64-linux-gnu/libpython3.11.so @' /tmp/gfootball/gfootball/build_game_engine.sh \
    && pip install --no-cache-dir --no-build-isolation --no-deps /tmp/gfootball \
    && rm -rf /tmp/gfootball /tmp/gfootball.tar.gz
