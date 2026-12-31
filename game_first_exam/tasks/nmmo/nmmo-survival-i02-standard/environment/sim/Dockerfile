FROM docker.io/library/python:3.10.19-slim-bookworm@sha256:23f63358922e79a794f71be8f3723c84e5ccca9638af3f74456dc73d6184499e
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev bash \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:nmmo-files-0.1.1@sha256:af56423a8380e4a9456874f9a5d4a31a27e4eaa98f7b40ba715acdc39ee4178f /requirements.txt /native/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /native/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:nmmo-files-0.1.1@sha256:af56423a8380e4a9456874f9a5d4a31a27e4eaa98f7b40ba715acdc39ee4178f /SOURCE.json /install_native.py /native/
COPY --from=ghcr.io/mll-lab-nu/efe:nmmo-files-0.1.1@sha256:af56423a8380e4a9456874f9a5d4a31a27e4eaa98f7b40ba715acdc39ee4178f /nmmo-2.0.2.tar.gz /native/nmmo-2.0.2.tar.gz
RUN python /native/install_native.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:nmmo-files-0.1.1@sha256:af56423a8380e4a9456874f9a5d4a31a27e4eaa98f7b40ba715acdc39ee4178f /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:nmmo-files-0.1.1@sha256:af56423a8380e4a9456874f9a5d4a31a27e4eaa98f7b40ba715acdc39ee4178f /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
