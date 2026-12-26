FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:soccer-arena-files-1.3.0@sha256:72a48bd99f441be8510ab3a07404c39a94dc034913f10f5bc15953337e437f60 /development_grader.py /instance_schema.py /tests/
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
