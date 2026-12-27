FROM docker.io/library/python:3.12.13-slim-trixie@sha256:d764629ce0ddd8c71fd371e9901efb324a95789d2315a47db7e4d27e78f1b0e9
RUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/core.py /kit/vendor/engine.py /kit/vendor/tank.hpp /kit/vendor/tank_main.cpp /srv/kit/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/judge/referee.cpp /kit/vendor/judge/cycles.hpp /srv/kit/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/baseline.cpp /tmp/baseline.cpp
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/baseline_service.py /kit/baseline_protocol.py /srv/
RUN g++ -std=c++20 -O2 -I/srv/kit /tmp/baseline.cpp /srv/kit/tank_main.cpp -o /srv/baseline \
    && rm /tmp/baseline.cpp \
    && PYTHONPATH=/srv/kit python3 -c "from pathlib import Path; import core; core.build_tool('referee', Path('/tmp/tank-build')).rename('/srv/referee')" \
    && rm -rf /tmp/tank-build
USER 65534:65534
CMD ["python3", "/srv/baseline_service.py"]
