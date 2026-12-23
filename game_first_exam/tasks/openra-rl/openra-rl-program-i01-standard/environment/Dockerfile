FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
WORKDIR /app
RUN mkdir -p /submission /app/output && chmod 777 /submission /app/output
COPY example.py /app/example.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /game_client.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.4.1@sha256:fd2cda38d357582a94eff75383fa8fa2acf0a04b93a3972b7f408938b5f0329a /collect.py /prepare_sdk.py /app/
RUN python -B /app/prepare_sdk.py
