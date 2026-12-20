FROM game-exam-collab-grader:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /grade.py /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.0@sha256:d00f9b5d047219a72b276bcb996509f08ef79a4bb4b05ed296963eb44812fdb8 /instance_schema.py /metric_rules.py /verify.py /native_grade.py /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
