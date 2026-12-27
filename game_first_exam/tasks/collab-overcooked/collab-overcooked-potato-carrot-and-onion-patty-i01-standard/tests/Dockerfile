FROM game-exam-collab-grader:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
ENV MODEL=gpt-4o
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.1@sha256:b15f7575c81cfde20fa91b42c0fe762dc49e78fb9ee9b21bef1a893a597bfe71 /instance_schema.py /metric_rules.py /verify.py /native_grade.py /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
