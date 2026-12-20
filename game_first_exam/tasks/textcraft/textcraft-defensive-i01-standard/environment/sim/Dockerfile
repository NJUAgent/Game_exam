FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /install_engine.py /srv/install_engine.py
RUN python /srv/install_engine.py /srv
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:textcraft-files-0.1.1@sha256:ab577b4f427c5bb14abd07c995d770fcd657c208bee32e2077d5eb5b78df125a /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
