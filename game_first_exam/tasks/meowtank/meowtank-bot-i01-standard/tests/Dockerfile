FROM docker.io/library/python:3.12.13-slim-trixie@sha256:d764629ce0ddd8c71fd371e9901efb324a95789d2315a47db7e4d27e78f1b0e9
RUN apt-get update && apt-get install -y --no-install-recommends g++ && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/core.py /kit/vendor/engine.py /kit/vendor/tank.hpp /kit/vendor/tank_main.cpp /workspace/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /kit/vendor/judge/referee.cpp /kit/vendor/judge/cycles.hpp /workspace/judge/
COPY --from=ghcr.io/mll-lab-nu/efe:meowtank-files-1.0.1@sha256:278435805cc85abdb3cfdbf33a60ff9b8d920a80acb236afcad032ae0631e11a /adapter.py /instance_schema.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-submission-files-0.1.2@sha256:ed417c322a56eca60d7b6d627574e8262aca55320dd26053ab6f484d0a6fb246 /submission_config.py /submission_grade.py /sandbox.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /reducers.py /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
