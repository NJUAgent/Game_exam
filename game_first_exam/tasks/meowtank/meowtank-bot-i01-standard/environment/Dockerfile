FROM docker.io/library/python:3.12.13-slim-trixie@sha256:d764629ce0ddd8c71fd371e9901efb324a95789d2315a47db7e4d27e78f1b0e9
RUN apt-get update && apt-get install -y --no-install-recommends g++ bash curl git ca-certificates nodejs npm && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/core.py /kit/vendor/engine.py /kit/vendor/tank.hpp /kit/vendor/tank_main.cpp /app/game/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/judge/referee.cpp /kit/vendor/judge/cycles.hpp /app/game/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/arena.py /kit/vendor/viewer.html /kit/vendor/LICENSE /kit/vendor/RULES_en.md /kit/starter.cpp /app/game/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/judge/fast.cpp /kit/vendor/judge/speed.cpp /app/game/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/practice.py /kit/baseline_client.py /kit/baseline_protocol.py /kit/restrict_practice.py /opt/tank-tools/
RUN python3 /opt/tank-tools/restrict_practice.py /app/game/tank.hpp && useradd --uid 10001 --create-home --shell /bin/bash tank && install -d -o tank -g tank /app/kit /app/output && cp -R /app/game/. /app/kit/ && chown -R tank:tank /app/kit && chmod +x /opt/tank-tools/practice.py && ln -s /opt/tank-tools/practice.py /usr/local/bin/tank-practice
WORKDIR /app
