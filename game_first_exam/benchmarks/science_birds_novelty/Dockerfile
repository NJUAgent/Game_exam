FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS native

RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless unzip \
        libasound2 libgl1 libgtk-3-0 libnss3 libx11-6 libxcursor1 libxi6 libxinerama1 libxrandr2 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir numpy==1.26.4 Pillow==11.3.0 opencv-python-headless==4.11.0.86 \
    && useradd --uid 10001 --create-home sciencebirds

RUN --mount=type=bind,from=science_upstream,target=/upstream \
    cd /upstream \
    && printf '%s\n' \
        '758043c6bba25dce842048cf2c5e426a611b828b4ad917718bb4e9cb65ae4b0d  linux.zip' \
        'f6e99601bfec34400454490437596f7e838363471f437bcaf5eebfba5dd23503  agent_client.py' \
        | sha256sum -c - \
    && unzip -q linux.zip -d /opt/science-birds \
    && install -m 0644 agent_client.py /opt/science-birds/agent_client.py \
    && chown -R sciencebirds:sciencebirds /opt/science-birds

# Unity's -nographics mode serves a solid grey bitmap even during live play.
RUN apt-get update \
    && apt-get install -y --no-install-recommends xvfb xauth libgl1-mesa-dri libglx-mesa0 \
    && rm -rf /var/lib/apt/lists/*
# Keep the upstream release unchanged. Only the launcher needs a compiler.
FROM maven:3.9.9-eclipse-temurin-17@sha256:f58d59b6273e785ac0a4477f6e9b5ba1d7731c75b906c0f7b34076f1851318cc AS launcher
WORKDIR /build
COPY --from=native /opt/science-birds/linux/game_playing_interface.jar ./
COPY ExamServer.java ./
RUN javac --release 17 -cp game_playing_interface.jar ExamServer.java

FROM native
COPY --from=launcher /build/ExamServer.class /opt/science-birds/linux/
COPY adapter.py instance_schema.py /opt/game-exam/
ENV PYTHONDONTWRITEBYTECODE=1 LIBGL_ALWAYS_SOFTWARE=1
WORKDIR /opt/science-birds/linux
USER sciencebirds
ENTRYPOINT ["xvfb-run", "-a", "-s", "-screen 0 1024x768x24", "java", "-cp", "game_playing_interface.jar:.", "ExamServer"]
