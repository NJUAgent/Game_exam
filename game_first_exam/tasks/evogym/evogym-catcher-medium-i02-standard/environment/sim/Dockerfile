FROM docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370
ENV PYTHONUNBUFFERED=1 LIBGL_ALWAYS_SOFTWARE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb xauth libglib2.0-0 libgl1 libglu1-mesa libgl1-mesa-dri libegl1 libgles2 \
    libsdl2-2.0-0 libfreetype6 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.4.0@sha256:757bd9f78ac42de3b7238172070d3479a03c9bc4ed24f3b37196647a4d0b5c13 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN echo f63c649c688adda1accad5f86731aad96606388a > /srv/evogym_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.4.0@sha256:757bd9f78ac42de3b7238172070d3479a03c9bc4ed24f3b37196647a4d0b5c13 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.4.0@sha256:757bd9f78ac42de3b7238172070d3479a03c9bc4ed24f3b37196647a4d0b5c13 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV EVOGYM_COMMIT_FILE=/srv/evogym_commit.txt
WORKDIR /srv
CMD ["xvfb-run", "-a", "python3", "/srv/server.py"]
