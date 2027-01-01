FROM game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a AS sdk
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.3@sha256:7f31d1b5686bd0010a929e8981254e8bf9796b03792ebb5462c984436d3ab101 /public_sdk.py /public_sdk.py
RUN python /public_sdk.py

# Use a clean final stage so test assets do not appear in any image layer.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d
COPY --from=sdk /usr/local /usr/local
COPY --from=sdk /vgdl /vgdl
COPY --from=sdk /public /sdk
ENV PYTHONPATH=/sdk:/vgdl SDL_VIDEODRIVER=dummy
ENTRYPOINT []
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=4 update \
    && apt-get -o Acquire::Retries=4 install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
WORKDIR /app
RUN mkdir -p /app/output && chmod 777 /app/output
COPY example.py submit.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/
