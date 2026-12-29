ARG CODEX_RUNTIME_SOURCE=codex-build
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS codex-build
COPY install_codex.py /install_codex.py
RUN python3 -I /install_codex.py

FROM ${CODEX_RUNTIME_SOURCE} AS codex-runtime

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN rm -rf /usr/local/lib/python3.12/ensurepip /usr/local/lib/python3.12/site-packages/pip* \
      /usr/local/bin/pip* /usr/bin/apt* /usr/bin/dpkg* /etc/apt /var/lib/apt /var/cache/apt
COPY --from=codex-runtime /codex-runtime/codex /opt/chess/codex
COPY --from=codex-runtime /codex-runtime/bwrap /codex-runtime/rg /usr/local/bin/
RUN printf '%s\n' \
      'dd5bfdf19d794dcc6fb482d2d5a2d9fb31d11f6caa44b303bb72890d461e8a02  /opt/chess/codex' \
      '77360cb751ccedc5971391444ac86a8a33c15b04d6b4a6fe45f5d25496e62c4c  /usr/local/bin/bwrap' \
      'e62198eb19b136b88c330af83647b5a962cb99b6b1f066758568f12de1974849  /usr/local/bin/rg' \
      | sha256sum -c - \
    && /opt/chess/codex --version | grep -Fx 'codex-cli 0.167.1'
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/_game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
COPY game_client.py /app/game_client.py
COPY bridge.py codex.toml codex_launcher.py sandbox_check.py /opt/chess/
RUN mkdir -p /app/output /app/tmp /run/chess/requests /run/chess/replies \
    && install -d -m 0700 /run/chess-private \
    && touch /run/chess-private/bridge-submit.jsonl \
    && printf 'reference\n' > /run/chess-private/codex-state \
    && printf '#!/bin/sh\nexec /usr/local/bin/python3 -I /opt/chess/codex_launcher.py "$@"\n' > /usr/local/bin/codex \
    && chmod 0755 /usr/local/bin/codex
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app
WORKDIR /app
ENTRYPOINT ["/bin/sh", "-c", "python3 -I /opt/chess/bridge.py & exec \"$@\"", "chess"]
