FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 PYGAME_HIDE_SUPPORT_PROMPT=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-files-0.4.1@sha256:ee609a2221dd2191f230ff7342e4d351275e8493a10783a3c016961bfe66e2e2 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-files-0.4.1@sha256:ee609a2221dd2191f230ff7342e4d351275e8493a10783a3c016961bfe66e2e2 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-files-0.4.1@sha256:ee609a2221dd2191f230ff7342e4d351275e8493a10783a3c016961bfe66e2e2 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-threat-files-1.0.0@sha256:12cfafc6e78f98f774757b9169037032d4becc3ac963e81a321bb20e17ea98fc /opponent.py /srv/opponent.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
