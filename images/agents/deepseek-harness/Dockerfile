# Harbor's built-in headless agent uses $HOME/.local/node/bin. Mount only
# the tools and never include the controller, game, task or credentials.
FROM docker.io/library/node:24.22.3-bookworm-slim AS builder
RUN mkdir -p /opt/game-exam-dsh/node/bin \
    && cp /usr/local/bin/node /opt/game-exam-dsh/node/bin/ \
    && npm install --prefix /opt/game-exam-dsh/npm --no-audit --no-fund --ignore-scripts @deepseek-ai/dsh@0.3.0-rc.4
COPY --chmod=755 dsh /opt/game-exam-dsh/bin/dsh
RUN /opt/game-exam-dsh/bin/dsh --version
FROM scratch
COPY --from=builder /opt/game-exam-dsh/ /opt/game-exam-dsh/
