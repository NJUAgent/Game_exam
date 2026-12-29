FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /metric_rules.py /tests/metric_rules.py
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:katomic-campaign-files-2.0.0@sha256:b418050909adbaf33bd45f38b16d0e8096cd0cd99c5643ff4ff0ef0977f4b939 /assembly_rules.py /tests/assembly_rules.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
