FROM node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3 AS tools
RUN npm install -g @openai/codex@0.167.1

FROM game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e AS sdk
# Only public engine and Python dependencies enter the player image or its layers.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get -o Acquire::Retries=4 update && apt-get -o Acquire::Retries=4 install -y --no-install-recommends bash curl git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=tools /usr/local/bin/node /usr/local/bin/
COPY --from=tools /usr/local/lib/node_modules/ /usr/local/lib/node_modules/
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && ln -s ../lib/node_modules/@openai/codex/bin/codex.js /usr/local/bin/codex \
    && test -x /usr/local/bin/codex
COPY --from=sdk /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=sdk /sdk/catan/board/ /sdk/catan/board/
COPY --from=sdk /sdk/catan/engine/ /sdk/catan/engine/
COPY --from=sdk /sdk/catan/models/ /sdk/catan/models/
COPY --from=sdk /sdk/catan/players/__init__.py /sdk/catan/players/basic_player.py /sdk/catan/players/helpers.py /sdk/catan/players/
COPY --from=sdk /sdk/catan/player.py /sdk/catan/game.py /sdk/catan/config.py /sdk/catan/diff.py /sdk/catan/
ENV PYTHONPATH=/sdk
ENTRYPOINT []
WORKDIR /app
RUN mkdir -p /submission /app/output && chmod 777 /submission /app/output
COPY example.py /app/example.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /game_client.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.1@sha256:ac542cb02e77934367b1b00ffd4bf6e53c0a8b825bbddb532b0f3180edbda934 /collect.py /app/
