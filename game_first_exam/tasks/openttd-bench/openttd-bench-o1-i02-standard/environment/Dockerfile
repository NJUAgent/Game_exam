FROM game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2 AS source
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=source /opt/openttd/client /opt/openttd/client
RUN chmod +x /opt/openttd/client/ottd && ln -s /opt/openttd/client/ottd /usr/local/bin/ottd
ENV OPENTTD_API_URL=http://sim:8000 PYTHONPATH=/opt/openttd/client
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV GAME_URL=http://sim:8001
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /control_clock.py /usr/local/bin/ottd-time
RUN chmod +x /usr/local/bin/ottd-time && mkdir -p /app/output
ENV OTTD_CONTROL_SECONDS=1200
