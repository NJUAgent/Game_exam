FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:crafter-files-0.4.0@sha256:33828bd8d621bcfe7486a8d717d53272a1bbe2115f5c9a8f52fd608afa8c5cab /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:crafter-files-0.4.0@sha256:33828bd8d621bcfe7486a8d717d53272a1bbe2115f5c9a8f52fd608afa8c5cab /metric_rules.py /tests/metric_rules.py
RUN chmod +x /tests/test.sh

COPY mode.json /tests/mode.json
COPY --from=ghcr.io/mll-lab-nu/efe:game-modes-files-0.3.1@sha256:55d31830ad30842c01ebe35cd9d532f23dcebae4f99ef120b9d51be0d2148580 /mode_grade.py /tests/mode_grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-modes-files-0.3.1@sha256:55d31830ad30842c01ebe35cd9d532f23dcebae4f99ef120b9d51be0d2148580 /mode_config.py /tests/mode_config.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.4-local@sha256:ef69a53559a4399dbb422aa936e824262743f505944a97e7732157c4c4555b7a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
