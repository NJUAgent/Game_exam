FROM docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370
ENV PYTHONUNBUFFERED=1 LIBGL_ALWAYS_SOFTWARE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb xauth libglib2.0-0 libgl1 libglu1-mesa libgl1-mesa-dri libegl1 libgles2 \
    libsdl2-2.0-0 libfreetype6 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.3.0@sha256:ddbfa9ac6555d80fb3ca609fd3402d19b6be8ccac24cc966276fa995e5146784 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
RUN echo f63c649c688adda1accad5f86731aad96606388a > /srv/evogym_commit.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.3.0@sha256:ddbfa9ac6555d80fb3ca609fd3402d19b6be8ccac24cc966276fa995e5146784 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:evogym-files-0.3.0@sha256:ddbfa9ac6555d80fb3ca609fd3402d19b6be8ccac24cc966276fa995e5146784 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV EVOGYM_COMMIT_FILE=/srv/evogym_commit.txt
WORKDIR /srv
CMD ["xvfb-run", "-a", "python3", "/srv/server.py"]
