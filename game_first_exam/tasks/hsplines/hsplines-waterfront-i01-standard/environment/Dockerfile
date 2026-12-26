FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN mkdir -p /app/output
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /city_tools.py /app/city_tools.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /city_manual.md /app/city_manual.md
