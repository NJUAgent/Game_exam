FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:agenticsts-files-0.1.7@sha256:3d4c6eda576f9e5934a22d34693ee44fd16241e4dffff847d9fd5ee32ce21beb /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:agenticsts-files-0.1.7@sha256:3d4c6eda576f9e5934a22d34693ee44fd16241e4dffff847d9fd5ee32ce21beb /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:agenticsts-files-0.1.7@sha256:3d4c6eda576f9e5934a22d34693ee44fd16241e4dffff847d9fd5ee32ce21beb /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:agenticsts-files-0.1.7@sha256:3d4c6eda576f9e5934a22d34693ee44fd16241e4dffff847d9fd5ee32ce21beb /sts_context.py /srv/sts_context.py
COPY --from=ghcr.io/mll-lab-nu/efe:agenticsts-files-0.1.7@sha256:3d4c6eda576f9e5934a22d34693ee44fd16241e4dffff847d9fd5ee32ce21beb /assets/ /srv/assets/
COPY --from=ghcr.io/mll-lab-nu/efe:agenticsts-files-0.1.7@sha256:3d4c6eda576f9e5934a22d34693ee44fd16241e4dffff847d9fd5ee32ce21beb /native_transport.py /srv/native_transport.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/native_transport.py", "--sidecar"]
