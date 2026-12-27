FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /install_engine.py /srv/install_engine.py
RUN python /srv/install_engine.py /srv
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
