FROM docker.io/library/python:3.12-slim@sha256:b43b9458e29ec22e8501296b519acd128e7b94377192e95501e7378577f710e9
RUN apt-get update && apt-get install -y --no-install-recommends g++ bash curl git ca-certificates nodejs npm && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/core.py /kit/vendor/engine.py /kit/vendor/tank.hpp /kit/vendor/tank_main.cpp /app/game/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/judge/referee.cpp /kit/vendor/judge/cycles.hpp /app/game/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/arena.py /kit/vendor/viewer.html /kit/vendor/LICENSE /kit/vendor/RULES_en.md /kit/starter.cpp /app/game/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/judge/fast.cpp /kit/vendor/judge/speed.cpp /app/game/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/practice.py /kit/baseline_client.py /kit/baseline_protocol.py /kit/restrict_practice.py /opt/tank-tools/
RUN python3 /opt/tank-tools/restrict_practice.py /app/game/tank.hpp && useradd --uid 10001 --create-home --shell /bin/bash tank && install -d -o tank -g tank /app/kit /app/output && cp -R /app/game/. /app/kit/ && chown -R tank:tank /app/kit && chmod +x /opt/tank-tools/practice.py && ln -s /opt/tank-tools/practice.py /usr/local/bin/tank-practice
WORKDIR /app
