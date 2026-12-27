FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-files-0.4.1@sha256:ee609a2221dd2191f230ff7342e4d351275e8493a10783a3c016961bfe66e2e2 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-files-0.4.1@sha256:ee609a2221dd2191f230ff7342e4d351275e8493a10783a3c016961bfe66e2e2 /metric_rules.py /tests/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:connectfour-threat-files-1.0.0@sha256:12cfafc6e78f98f774757b9169037032d4becc3ac963e81a321bb20e17ea98fc /opponent.py /tests/opponent.py
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
