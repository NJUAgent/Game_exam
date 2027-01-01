FROM game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2 AS source
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=4 update \
    && apt-get -o Acquire::Retries=4 install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=source /opt/openttd/client /opt/openttd/client
RUN chmod +x /opt/openttd/client/ottd && ln -s /opt/openttd/client/ottd /usr/local/bin/ottd
ENV OPENTTD_API_URL=http://sim:8000 PYTHONPATH=/opt/openttd/client
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV GAME_URL=http://sim:8001
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.3@sha256:01f76bd344f8419343bd71e7212c8b4d0ac485615d7c782a49c3c873e97c9e72 /control_clock.py /usr/local/bin/ottd-time
RUN chmod +x /usr/local/bin/ottd-time && mkdir -p /app/output
ENV OTTD_CONTROL_SECONDS=1200
