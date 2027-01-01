FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
WORKDIR /app
RUN mkdir -p /app/output && chmod 777 /app/output
COPY example.py /app/example.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.5.0@sha256:c6f9a977285fb81333999c918b1ea004fc278c8a2a46bbc91aa100229571ce72 /prepare_sdk.py /app/
RUN python -B /app/prepare_sdk.py
