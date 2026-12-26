FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
COPY --from=ghcr.io/mll-lab-nu/efe:vizdoom-files-1.6.0@sha256:ed67cc3a982d67ce9a260665220ce718ad613ee28e19bbbce0b24bedeae1a80a /requirements.txt /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends libsdl2-2.0-0 libgl1 libglib2.0-0 ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --only-binary=:all: --require-hashes -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:vizdoom-files-1.6.0@sha256:ed67cc3a982d67ce9a260665220ce718ad613ee28e19bbbce0b24bedeae1a80a /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:vizdoom-files-1.6.0@sha256:ed67cc3a982d67ce9a260665220ce718ad613ee28e19bbbce0b24bedeae1a80a /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:vizdoom-files-1.6.0@sha256:ed67cc3a982d67ce9a260665220ce718ad613ee28e19bbbce0b24bedeae1a80a /vizdoom_actions.py /srv/vizdoom_actions.py
COPY --from=ghcr.io/mll-lab-nu/efe:vizdoom-files-1.6.0@sha256:ed67cc3a982d67ce9a260665220ce718ad613ee28e19bbbce0b24bedeae1a80a /vizdoom_server.py /srv/vizdoom_server.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/vizdoom_server.py"]
