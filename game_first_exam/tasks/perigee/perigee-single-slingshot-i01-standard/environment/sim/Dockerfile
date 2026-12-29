FROM docker.io/library/node:22.23.2-bookworm-slim@sha256:43aeff40f4afc22e83f7589a2f37e111cff5ca84529571f1c8415bcc5fcc21b2 AS node-base
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=node-base /usr/local/bin/node /usr/local/bin/node
ADD --checksum=sha256:1cdb2f2c489052bedb75c85607e0b4da1ada2b3fcc26f63723d1c8903b514287 https://codeload.github.com/ctkrug/perigee/tar.gz/abfb5f5331faa66c83579ab3d7b75126ba440518 /tmp/perigee.tar.gz
RUN mkdir -p /srv/native && tar -xzf /tmp/perigee.tar.gz -C /srv/native --strip-components=1 \
    --wildcards '*/LICENSE' '*/package.json' '*/src/*' && rm /tmp/perigee.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:perigee-files-2.1.0@sha256:794a6313ee60d54c58ad3ce66fe7e8448591934a7e3b2e22af40688107037872 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:perigee-files-2.1.0@sha256:794a6313ee60d54c58ad3ce66fe7e8448591934a7e3b2e22af40688107037872 /adapter.py /instance_schema.py /metric_rules.py /flight.mjs /replay.html /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
