FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app:/opt
RUN mkdir -p /app/output
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:factorio-files-0.8.0@sha256:63887d2a4c91ab044ada2ca8f46311490e20a3f7af46b4fade607bfcecb0c2e4 /fle_client.py /opt/
