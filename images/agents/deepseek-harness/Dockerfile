# Build before a Harbor job starts. This image contains tools, never credentials,
# game state, instructions, solutions, or logs. Mount only /opt/game-exam-dsh.
FROM docker.io/library/node:24.11.1-bookworm-slim@sha256:48abc13a19400ca3985071e287bd405a1d99306770eb81d61202fb6b65cf0b57 AS node
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS builder
COPY --from=node /usr/local/ /opt/game-exam-dsh/node/
ENV PATH="/opt/game-exam-dsh/node/bin:${PATH}"
RUN npm install --prefix /opt/game-exam-dsh/npm --no-audit --no-fund @deepseek-ai/dsh@0.2.2-rc.1 \
    && npm cache clean --force
RUN python3 -m venv /opt/game-exam-dsh/acp \
    && /opt/game-exam-dsh/acp/bin/pip install --no-cache-dir agent-client-protocol==0.12.1
COPY dsh /opt/game-exam-dsh/bin/dsh
RUN chmod 755 /opt/game-exam-dsh/bin/dsh \
    && /opt/game-exam-dsh/bin/dsh --version \
    && /opt/game-exam-dsh/acp/bin/python -c 'from acp import text_block; assert text_block("probe").text == "probe"'
FROM scratch
COPY --from=builder /opt/game-exam-dsh/ /opt/game-exam-dsh/
LABEL org.opencontainers.image.title="Game Exam DSH toolchain" \
      org.opencontainers.image.version="dsh-0.2.2-rc.1-node-24.11.1-acp-0.12.1"
