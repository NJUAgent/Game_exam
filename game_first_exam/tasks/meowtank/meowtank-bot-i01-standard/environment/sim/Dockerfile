FROM docker.io/library/python:3.12-slim@sha256:b43b9458e29ec22e8501296b519acd128e7b94377192e95501e7378577f710e9
RUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/core.py /kit/vendor/engine.py /kit/vendor/tank.hpp /kit/vendor/tank_main.cpp /srv/kit/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/judge/referee.cpp /kit/vendor/judge/cycles.hpp /srv/kit/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/vendor/baseline.cpp /tmp/baseline.cpp
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.0@sha256:0d1c55c5805a808f258fea7cbb64dcb0a9d5ac2e822ecfd3a2ccd478df28f172 /kit/baseline_service.py /kit/baseline_protocol.py /srv/
RUN g++ -std=c++20 -O2 -I/srv/kit /tmp/baseline.cpp /srv/kit/tank_main.cpp -o /srv/baseline \
    && rm /tmp/baseline.cpp \
    && PYTHONPATH=/srv/kit python3 -c "from pathlib import Path; import core; core.build_tool('referee', Path('/tmp/tank-build')).rename('/srv/referee')" \
    && rm -rf /tmp/tank-build
USER 65534:65534
CMD ["python3", "/srv/baseline_service.py"]
