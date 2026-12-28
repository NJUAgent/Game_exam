FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get -o Acquire::Retries=3 update \
    && apt-get -o Acquire::Retries=3 install -y --no-install-recommends xvfb xauth fontconfig fonts-dejavu-core libxext6 libxi6 libxrender1 libxtst6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:microrts-files-1.0.0@sha256:d1530bea3b9c0c9fb4e2edbd932abed58ac284e7efc93fbb5f36403c882cd87d /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps --ignore-requires-python -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:microrts-files-1.0.0@sha256:d1530bea3b9c0c9fb4e2edbd932abed58ac284e7efc93fbb5f36403c882cd87d /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:microrts-files-1.0.0@sha256:d1530bea3b9c0c9fb4e2edbd932abed58ac284e7efc93fbb5f36403c882cd87d /instance_schema.py /srv/instance_schema.py
COPY game_first_exam/tasks/microrts/microrts-light-rush-i01-standard/environment/sim/instance.json /srv/instance.json
WORKDIR /repo
CMD ["python3", "/srv/server.py"]
