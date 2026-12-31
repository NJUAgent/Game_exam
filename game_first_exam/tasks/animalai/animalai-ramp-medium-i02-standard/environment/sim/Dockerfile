FROM docker.io/library/python:3.14-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7
ENV PYTHONUNBUFFERED=1 LIBGL_ALWAYS_SOFTWARE=1 ANIMALAI_CACHE=/srv/animalai-cache
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb xauth ca-certificates git curl \
    libglib2.0-0 libgl1 libglu1-mesa libgl1-mesa-dri libegl1 libgles2 libgbm1 \
    libx11-6 libxrandr2 libxcursor1 libxinerama1 libxi6 libxext6 libxfixes3 libxrender1 \
    libasound2 libpulse0 libgstreamer1.0-0 libgstreamer-plugins-base1.0-0 libgomp1 \
    libsdl2-2.0-0 libfreetype6 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:animalai-files-0.2.0@sha256:924c2867d5bf3bd063c9246eabfd4c68af2aa9f6e792ecab4465e0b961d290a9 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN python -c "from animalai.download import download_binary; print(download_binary())"
RUN echo a6404f8211379eaf9ad19b44b17944354986079c > /srv/animalai_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:animalai-files-0.2.0@sha256:924c2867d5bf3bd063c9246eabfd4c68af2aa9f6e792ecab4465e0b961d290a9 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:animalai-files-0.2.0@sha256:924c2867d5bf3bd063c9246eabfd4c68af2aa9f6e792ecab4465e0b961d290a9 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV ANIMALAI_COMMIT_FILE=/srv/animalai_commit.txt
WORKDIR /srv
CMD ["xvfb-run", "-a", "python3", "/srv/server.py"]
