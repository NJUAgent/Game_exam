FROM docker.io/library/node:22.23.4-bookworm-slim@sha256:5ec23b7c622b00547753bc6ffd78085dd868a68aeb41c8e0a1418f033e13d96d AS native
WORKDIR /build
COPY --from=ghcr.io/mll-lab-nu/efe:billiards-files-0.3.0@sha256:96692baee50e31e9481133a3085d07ec31dc0fb3d23dce8fe5a77a55bce2195f /native/ /build/
RUN npm ci --ignore-scripts --no-audit --no-fund
RUN /bin/sh /build/source.sh
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 BILLIARDS_RECORD=/data
COPY --from=native /usr/local/bin/node /usr/local/bin/node
COPY --from=native /build/engine.mjs /opt/billiards/engine.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:billiards-files-0.3.0@sha256:96692baee50e31e9481133a3085d07ec31dc0fb3d23dce8fe5a77a55bce2195f /native/LICENSE /opt/billiards/LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:billiards-files-0.3.0@sha256:96692baee50e31e9481133a3085d07ec31dc0fb3d23dce8fe5a77a55bce2195f /native/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:billiards-files-0.3.0@sha256:96692baee50e31e9481133a3085d07ec31dc0fb3d23dce8fe5a77a55bce2195f /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:billiards-files-0.3.0@sha256:96692baee50e31e9481133a3085d07ec31dc0fb3d23dce8fe5a77a55bce2195f /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:billiards-files-0.3.0@sha256:96692baee50e31e9481133a3085d07ec31dc0fb3d23dce8fe5a77a55bce2195f /metric_rules.py /srv/metric_rules.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
