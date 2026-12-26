FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /metric_rules.py /tests/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /catalog.json /tests/catalog.json
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
